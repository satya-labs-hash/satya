"""Check retention and seal weights, code and tests before opening the exam."""
import sys,json,csv
from pathlib import Path
from seal05 import check_locked as previous
from cases01 import digest
from check01 import check,read
from retention04 import compare
from roles06 import load

TESTS={"holdlaw06.py":"7b984ee91914852c6efbeff346224f0c755ad35f1b082f4259679715115710dd",
       "holdfacts06.py":"20f2152130c606ea0d82d2792d20c422bc4edf8e340d4c842af4e4ac33170f6a",
       "holdtransfer06.py":"2082af5566d14d9cb8209a7cb7d3667ee71dc4453ac59725844b1ab6c925c999"}
def identity(root):
    d=root/"satya06"
    previous(root);load(root)
    for n,h in TESTS.items():
        check(digest(Path(__file__).with_name(n))==h,"Changed holdout "+n)
    return dict(previous=digest(root/"satya05b/locked.json"),files={n:digest(d/n) for n in
                ("roles.npz","train.jsonl","valid.jsonl","training.json")},
                code={n:digest(Path(__file__).with_name(n)) for n in
                ("roles06.py","fit06.py","trainlaw06.py","classify06.py","reader06.py","context06.py",
                 "audit06.py","replay06.py","lock06.py")},tests=TESTS)
def check_locked(root):
    check(identity(root)==read(root/"satya06/locked.json"),"Frozen model changed")
def seal(root):
    d=root/"satya06";f=d/"locked.json"
    meta=identity(root)
    for name in ("prior","old"):
        for k,r in read(d/(name+".json")).items():
            check(not r["b"]["lost"] and not r["b"]["unsafe"],"0.5b retention failure "+k)
    check(compare(root/"satya04/regression.jsonl",d/"old-archive.tsv","0.6")["passes_strict_retention"],"Archive loss")
    with (d/"11道逐题复查.tsv").open(encoding="utf-8-sig") as fh:
        results=list(csv.DictReader(fh,delimiter="\t"))
    with (root/"satya05b/所有新题退步记录.tsv").open(encoding="utf-8-sig") as fh:
        baseline=list(csv.DictReader(fh,delimiter="\t"))
    rows=lambda rs:sorted((r["原文"],r["问题"],r["标注"],r["0.4"],r["0.5b"]) for r in rs)
    check(len(results)==11 and rows(results)==rows(baseline),"Wrong regression bank")
    check(all(r["应引"]==r["实引"] and r["0.6"]==r["标注"] for r in results),"Regression not resolved")
    if not f.exists():
        with f.open("x") as fh:json.dump(meta,fh,indent=2)
    check_locked(root)
    print("Sealed",digest(f))
if __name__=="__main__":seal(Path(sys.argv[1]))
