"""Replay the full 0.6c stress set, retaining single-call evidence and checking all answer keys."""
import csv,json,sys
from pathlib import Path
from check01 import check
from verify03 import NAMES
from cases01 import digest
from audit06c import parse
from verify06 import exam

def baseline(root):
    from classify06c import Reader
    old=root/"satya06c"
    d=root/"satya07";d.mkdir(exist_ok=True)
    records=exam(root)
    with (old/"individual-independent.tsv").open(encoding="utf-8-sig") as fh:
        hist=list(csv.DictReader(fh,delimiter="\t"))
    engine=Reader(root)
    out=[]
    for r,h in zip(records,hist,strict=True):
        p,q=r["passage"],r["question"]
        check((p,q)==(h["原文"],h["问题"]),"Input mismatch")
        z=engine.predict(p,q)
        check(NAMES[z["choice"]]==h["0.6c"] and z["reason"]==h["最终路径"],"Prior inference mismatch")
        wrong=z["choice"]!=r["label"]
        typ="unsupported" if wrong and r["label"]=="unknown" else "lost" if wrong and h["0.5b"]==h["标注"] else "other"
        out.append(dict(id=r["id"],passage=p,question=q,category=typ,label=r["label"],prior=z))
    check(sum(r["category"]=="unsupported" for r in out)==10 and sum(r["category"]=="lost" for r in out)==2,"Wrong bank")
    f=d/"baseline.jsonl"
    f.write_text("".join(json.dumps(t)+"\n" for t in out))
    print(len(out),digest(f))
    for t in out:
        if t["category"]!="other":print(t["id"],t["category"],t["prior"]["reason"])
if __name__=="__main__":baseline(Path(sys.argv[1]))
