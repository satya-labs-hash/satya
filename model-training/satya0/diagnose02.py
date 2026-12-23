"""Controlled interventions on *unchanged* 0.1 weights. No test generator is imported."""
import json
from pathlib import Path
import random
import re
import sys
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from cases01 import ROLES, SUFFIX, LABELS, digest, read_data
from check01 import check, read
from model import load_model
from stage01 import scores, answer_ids
from train import log_json

HIGH = "administrator director person government corporation individual principal official".split()
LOW = "resident passenger sponsor auditor parent tenant buyer supplier".split()
ROLE = re.compile(r"\b(?:" + "|".join(ROLES["train"]) + r")\b")
NEW = "researcher editor professor runner carpenter dentist actor farmer".split()


def split_token(t, r):
    original = t.encode(" " + r)
    if len(original.ids) != 1:
        return original.ids
    key = original.tokens[0]
    for i in range(len(key)-1, 0, -1):
        parts = [t.token_to_id(x) for x in (key[:i],key[i:])]
        if None not in parts and t.decode(parts) == " "+r:
            return parts
    raise ValueError(r)


def make(old, t):
    rows = read(old / "v3-actors_train.json")
    rng = random.Random(785)
    names = [r for r in ROLES["train"] if len(t.encode(" "+r).ids)==1]
    assert all(len(t.encode(" "+r).ids)==1 for r in HIGH+LOW)
    assert all(len(t.encode(" "+r).ids)>1 for r in NEW)
    sets = {}
    for i in range(0,len(rows),4):
        four = rows[i:i+4]
        a, b = list(dict.fromkeys(ROLE.findall(four[0]["question"])))
        if a not in names or b not in names:
            continue
        fresh = rng.sample(HIGH+LOW,2)
        variants = {"original":(a,b), "familiar":rng.sample([w for w in names if w not in (a,b)],2),
                    "high":rng.sample(HIGH,2), "low":rng.sample(LOW,2), "multi":rng.sample(NEW,2),
                    "first":(fresh[0],b), "second":(a,fresh[1]), "swapped":(b,a),
                    "split_only":(a,b)}
        for variant, aliases in variants.items():
            mapping = dict(zip((a,b),aliases))
            for j, row in enumerate(four):
                text = row["question"]
                assert ROLE.findall(text) == [a,b,(a,b)[j%2]]
                prompt = ROLE.sub(lambda m: mapping[m.group()], text)
                seq = t.encode(prompt + SUFFIX).ids
                if variant == "split_only":
                    plan = {t.encode(" "+r).ids[0]:split_token(t,r) for r in (a,b)}
                    split = [part for token in seq for part in plan.get(token,[token])]
                    check(len(split)==len(seq)+3 and t.decode(seq)==t.decode(split), "Non-identical text")
                    seq = split
                sets.setdefault(variant, []).append(dict(id=row["id"], question=prompt,
                    target=j%2, label=row["label"], ids=seq))
    return sets


def run(root):
    old = root / "satya01-v3"
    out = root / "satya02-diagnosis"
    out.mkdir(exist_ok=True)
    t = Tokenizer.from_file(str(old/"data/tokenizer.json"))
    model = load_model(old)
    checkpoint = digest(old / "model.safetensors")
    check(checkpoint == read(old/"actors-final.json")["checkpoints"]["v3"], "Old model changed")
    freq = Counter()
    for line in (root/"satya0-v1/data/train.jsonl").read_text().splitlines():
        freq.update(re.findall("[a-z]+",json.loads(line)["text"].lower()))
    material = {p for row in read_data(old/"data","train") for p in row["prompt"]}
    counts = {r:[freq[r],len(t.encode(" "+r).ids)] for r in HIGH+LOW+NEW+ROLES["train"]}
    results = {"checkpoint":checkpoint, "words":counts, "code":digest(Path(__file__)), "tests":{}}
    for name, rows in make(old,t).items():
        pos = np.array([len(r["ids"])-1 for r in rows],dtype=np.int32)
        x = np.zeros((len(rows),int(pos.max()+1)),dtype=np.int32)
        for i,r in enumerate(rows):
            x[i,:len(r["ids"])]=r["ids"]
        raw = scores(model, (x,pos,None),answer_ids(t))
        for r,v in zip(rows,raw):
            r["prediction"] = LABELS[v.argmax()] if (v==v.max()).sum()==1 else "tie"
            r["correct"] = r["prediction"] == r["label"]
            r["logits"] = v.tolist()
        report = {"n":len(rows),"groups":len(rows)//4,"correct":sum(r["correct"] for r in rows),
                  "four":sum(all(q["correct"] for q in rows[k:k+4]) for k in range(0,len(rows),4)),
                  "query_1":sum(r["correct"] for r in rows[0::2]),
                  "query_2":sum(r["correct"] for r in rows[1::2]),
                  "same_answer":sum(a["prediction"]==b["prediction"]!="tie" for a,b in zip(rows[::2],rows[1::2])),
                  "old_prompt_overlap":sum(r["question"] in material for r in rows)}
        results["tests"][name] = report
        print(name,report,flush=True)
        log_json(out/f"{name}.json",rows)
    log_json(out/"results.json",results)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
