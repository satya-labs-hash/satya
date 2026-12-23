"""Let the model learn from both unique and repeated overlaps. No actor dictionaries."""
from collections import Counter
from pathlib import Path
import json
import random
import re
import sys
import shutil

import mlx.core as mx
import numpy as np

from cases01 import LABELS, SUFFIX, digest, read_data
from corpus02 import generate, actors
from match02 import WORD, BOUNDARY, MatchSatya, pad, load_marked
from model import Config


def tokens_and_flags(prompt, encoded, vocab):
    boundaries = [m.end() for m in BOUNDARY.finditer(prompt)]
    if not boundaries:
        return encoded.ids
    cut = boundaries[-1]
    terms = list(WORD.finditer(prompt[:cut]))
    counts = Counter(m[0].casefold() for m in terms)
    asked = {m[0].casefold() for m in WORD.finditer(prompt[cut:])}
    spans = [(m.start(),m.end(), min(2,counts[m[0].casefold()]))
             for m in terms if m[0].casefold() in asked]
    flags = [max((level for a,b,level in spans if a<e and s<b),default=0)
             for s,e in encoded.offsets]
    return [i+f*vocab for i,f in zip(encoded.ids,flags,strict=True)]


def vectors(prompts, tokenizer):
    texts = [p.strip() for p in prompts]
    if not all(texts):
        raise ValueError("Empty question")
    enc = tokenizer.encode_batch([p+SUFFIX for p in texts])
    return pad([tokens_and_flags(p, e, tokenizer.get_vocab_size())
                for p,e in zip(texts,enc,strict=True)])


def encode_marked(rows, tokenizer):
    texts = [p for row in rows for p in row["prompt"]]
    labels = [LABELS.index(a) for row in rows for a in row["label"]]
    if len(texts)!=len(labels):
        raise ValueError("Wrong answer count")
    return *vectors(texts,tokenizer),np.array(labels,dtype=np.int32)


class RepeatSatya(MatchSatya):
    def __init__(self, config):
        super().__init__(config)
        self.repeated = self.marker*.7

    def representations(self, ids):
        if not 0<ids.shape[1]<=self.context:
            raise ValueError("Context exceeded")
        many = ids>=2*self.vocab
        one = (ids>=self.vocab) & ~many
        word = mx.where(many,ids-2*self.vocab,mx.where(one,ids-self.vocab,ids))
        x = self.embedding[word]+one[...,None]*self.marker+many[...,None]*self.repeated
        for block in self.blocks:
            x = block(x)
        return self.norm(x)


def initialize(prior):
    net = load_marked(prior)
    model = RepeatSatya(Config(**json.loads((prior/"config.json").read_text())["model"]))
    model.update(net.parameters(),strict=True)
    model.repeated = net.marker*.7
    mx.eval(model.parameters())
    return model


def load_repeat(run):
    config = json.loads((run/"config.json").read_text())
    if config.get("overlap_sha256")!=digest(Path(__file__)):
        raise ValueError("Unexpected repeat encoder")
    net = RepeatSatya(Config(**config["model"]))
    net.load_weights(str(run/"model.safetensors"),strict=True)
    net.eval()
    mx.eval(net.parameters())
    return net


def enhanced(rng, split, i):
    names = actors(rng,split)
    a,b,c = names
    subject = rng.choice(["policy","file","document","contract","office","clerk","agency","summary",
                          "record","agreement","order","rule","director","council","clause"])
    names_in_text = (a,b) if rng.random()<.5 else (b,a)
    filler = rng.choice([
        "The {s} lists {a} and {b}. ", "Both {a} and {b} are on the agenda. ",
        "The {s} refers to {a} as well as {b}. ", "The {s} records both names. ",
        "All applications are dated. ", "The {s} reports that {a} contacted {b}. ",
        "An entry concerns {a} and {b}. ", "This {s} concerns {a}. ",
        "The {s} was reviewed yesterday. ", ""])
    filler = filler.format(s=subject,a=names_in_text[0],b=names_in_text[1])
    # The extra statement never assigns a legal status.
    missing = i%4==0
    silence = (rng.choice(["No decision is given for anyone else. ","Nothing is known for other parties. ",
                           "Authority is unspecified for unlisted parties. ","Other cases remain undecided. ",
                           "The text does not resolve any other request. "]) if missing else "")
    from cases01 import ACTIONS
    act = rng.choice(ACTIONS[split])
    patterns = [
        ("{x} may {act}","{x} may not {act}"),
        ("{x} is permitted to {act}","{x} is prohibited from acting to {act}"),
        ("{x} can {act}","{x} cannot {act}"),
        ("{x} has permission to {act}","{x} has no permission to {act}"),
        ("{x} is free to {act}","{x} must not {act}"),
        ("it is allowed for {x} to {act}","it is forbidden for {x} to {act}"),
        ("it is permissible for {x} to {act}","it is prohibited for {x} to {act}"),
        ("the agreement permits {x} to {act}","the agreement forbids {x} to {act}"),
        ("the rule authorizes {x} to {act}","the rule does not authorize {x} to {act}"),
        ("{x} is allowed to {act}","{x} is not allowed to {act}"),
    ]
    pattern = rng.choice(patterns)
    ask = rng.choice(["What is the status of {x} under the {s}?", "Which decision applies to {x}?",
                      "How is {x}'s request to {act} classified?", "What applies to {x}?",
                      "According to the {s}, can {x} {act}?", "Does the {s} allow {x} to {act}?",
                      "What does the text say about {x}?", "How does the agreement treat {x}?",
                      "Under the {s}, what may {x} do?", "What does the {s} establish for {x}?",
                      "What is the rule for {x} to {act}?", "How would the request by {x} be treated?"])
    query = [rng.randrange(2),2] if missing else [0,1]
    rng.shuffle(query)
    position = rng.randrange(3)
    first = rng.randrange(2)
    rows = []
    for turn in (0,1):
        v = (turn+first)%2
        status = [v,1-v,3]
        clauses = []
        for j in range(2):
            clause=pattern[status[j]].format(x=names[j],act=act)
            clauses.append(clause[0].upper()+clause[1:]+". ")
        clauses.insert(position,filler)
        rule = silence+"".join(clauses)
        rows.append(dict(id=f"repeat-{split}-{i}-{turn}",category="missing" if missing else "multi",
                         prompt=[rule+ask.format(x=names[j],s=subject,act=act) for j in query],
                         label=[LABELS[status[j]] for j in query]))
    return rows


def prepare(root):
    src = root/"satya02-data"
    dest = root/"satya02-repeat/data"
    dest.mkdir(parents=True,exist_ok=False)
    rng=random.Random(582)
    seen=set()
    manifest={}
    for split,groups,keep in (("train",1792,1536),("valid",224,128)):
        old=read_data(src,split)
        rows=rng.sample(old,keep)
        seen.update(p for r in old for p in r["prompt"])
        for i in range(groups):
            for trial in range(100):
                group=enhanced(rng,split,i)
                prompts={p for r in group for p in r["prompt"]}
                if len(prompts)==4 and not seen.intersection(prompts):
                    break
            else:
                raise ValueError("Could not generate distinct prompts")
            seen.update(prompts)
            rows.extend(group)
        file=dest/f"{split}.jsonl"
        file.write_text("".join(json.dumps(row)+"\n" for row in rows))
        manifest[split]=dict(sha256=digest(file),rows=len(rows),groups=groups,retained_pairs=keep)
    file=dest/"binary.jsonl"
    shutil.copyfile(src/file.name,file)
    manifest["binary"]=dict(sha256=digest(file),rows=len(file.read_text().splitlines()))
    (dest/"manifest01.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(manifest)


if __name__=="__main__":
    prepare(Path(sys.argv[1]))
