"""Generate reviewed QA. Never remove a necessary fact or omit it from a paired question."""
from pathlib import Path
import random
import json
import sys
from collections import Counter
from cases01 import read_data,digest
from corpus03 import gerund,pair,legal_rows
from corpus03b import new_law
import lawtrain03,longtrain03

LEADS=["","Use the provision alone. ","The following is a quotation from the relevant section. ",
       "Interpret this legal text in context. ","Consider only the following clause. ",
       "For this inquiry rely solely on the quoted language. ",
       "Only this source can supply an answer. ",
       "Consider the language that follows, subject to the stated facts. "]
ASK=[
 "What does the provision say about {}?", "How should we characterize {}?",
 "Under that paragraph, how is {} treated?", "What does the relevant passage establish regarding {}?",
 "Which legal status attaches to {} under the stated circumstances?", "How does the provision treat {}?",
 "What is the position in relation to {}?", "How should the reader classify {} in light of this text?",
 "How would you classify {} under this provision?", "How is {} dealt with in that paragraph?",
 "What conclusion follows from this language about {}?",
 "How is {} characterized by the provision in question?",
 "What is established here as to {} in the situation described?",
 "Under this text, what conclusion follows concerning {} on the facts provided?",
 "Within the terms of this paragraph, what can be said concerning {}?",
 "What legal conclusion does the above language support regarding {} in this instance?",
 "How do the terms of the law bear on {} with respect to this matter?"
]
PREFIX=["{}","the issue of {}","the question of {}","the proposed act of {}","the possibility of {}"]
DEFAULT=["Assume all applicable conditions hold and that there is no exception.",
         "The stated prerequisites are satisfied and no exception applies.",
         "Treat the legal conditions in the text as met. There is no other exception.",
         "The facts meet the requirements in the quoted provision. No exception applies."]


def get_seeds(root):
    import wording03
    path=root/"satya0-v1/data/train.jsonl"
    seeds=lawtrain03.cases(path)+longtrain03.cases(path)
    wording=wording03.phrasings()
    assert len(seeds)==len(wording)==96
    split={s:{row['section'] for row in read_data(root/"satya03b/data",s) if 'section' in row}
           for s in ("train","valid")}
    assert not split['train'] & split['valid']
    grouped={"train":[],"valid":[]}
    for r,(good,bad) in zip(seeds,wording,strict=True):
        assert good!=bad and min(len(good),len(bad))>6
        r=dict(r,yes=good,no=bad)
        [(s)]=[s for s in grouped if r["section"] in split[s]]
        grouped[s].append(r)
    return grouped


def legal(rng,r,split,i):
    fact=r.get('fact') or rng.choice(DEFAULT)
    lead=rng.choice(LEADS)
    source=rng.choice(['"{}"','"{}"','{}']).format(r['quote'])
    stem=lead+source+" "+fact+" "
    ask=rng.choice(ASK)
    prefix=rng.choice(PREFIX)
    def render(phrase,template=ask):
        return stem+template.format(prefix.format(phrase))
    pos=r["who"]+" "+gerund(rng.choice([r["action"],r.get("paraphrase",r["action"])]))
    direct=r["who"]+" "+gerund(r["action"])
    good=rng.choice([r["yes"],r["yes"],r["yes"],pos])
    kind=rng.randrange(10)
    first=render(good)
    second_label="unknown"
    if kind<3:
        # Same framing, free wording on both sides.
        second=render(r["no"])
        cls="free"
    elif kind==3:
        second=render(r["other"]+" "+gerund(r["action"]))
        cls="actor"
    elif kind==4:
        second=render(r["who"]+" "+gerund(r["alt"]))
        cls="action"
    elif kind==5:
        second=first.replace(r['quote'],rng.choice(["[not provided]","[quotation missing]",
               "A merchant may record the serial number of a radio.",
               "Local newspapers must inform the publisher of any change of address."]))
        cls="withheld"
    else:
        first=render(r["yes"])
        second=render(rng.choice([direct,pos]),rng.choice([a for a in ASK if a!=ask]))
        second_label=r["label"]
        cls="consistent"
    assert fact in first and fact in second
    return pair(rng,f"review-{split}-{i}",cls,[first,second],[r['label'],second_label],
                section=r["section"],quote=r["quote"],fact=fact)


def generate(root,dest):
    rng=random.Random(9931)
    seeds=get_seeds(root)
    manifest={}
    seen=set()
    for split,n,ns,na,nb in (('train',2048,1024,1280,768),('valid',256,128,128,64)):
        old=read_data(root/"satya03/data",split)
        rows=rng.sample([r for r in old if not r.get('section')],na)
        seen.update(p for r in old for p in r['prompt'])
        rows.extend(rng.sample([r for r in read_data(root/"satya02-data",split)
                                if not seen.intersection(r['prompt'])],nb))
        seen.update(p for r in rows for p in r['prompt'])
        pool=seeds[split]
        for i in range(n+ns):
            if i<n and not i%len(pool):
                rng.shuffle(pool)
            for _ in range(200):
                item=legal(rng,pool[i%len(pool)],split,i) if i<n else new_law(rng,split,i)
                if len(set(item["prompt"]))==2 and not seen.intersection(item['prompt']):
                    break
            else:
                raise RuntimeError("Unable to generate unique questions")
            rows.append(item)
            seen.update(item["prompt"])
        path=dest/(split+".jsonl")
        path.write_text("".join(json.dumps(r)+"\n" for r in rows))
        manifest[split]=dict(sha256=digest(path),rows=len(rows),seeds=len(pool),
              sections=len({r['section'] for r in pool}),labels=Counter(y for r in rows for y in r["label"]))
    binary=dest/"binary.jsonl"
    binary.write_bytes((root/"satya03/data/binary.jsonl").read_bytes())
    manifest["binary"]=dict(rows=1024,sha256=digest(binary))
    (dest/"manifest01.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(manifest)


if __name__=="__main__":
    root=Path(sys.argv[1])
    dest=root/"satya03c/data"
    dest.mkdir(parents=True,exist_ok=False)
    generate(root,dest)
