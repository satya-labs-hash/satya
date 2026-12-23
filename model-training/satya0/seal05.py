"""Immutable inference manifest, including both earlier readers and the second-pass extension."""
from pathlib import Path
import sys,json
from check01 import check,read
from cases01 import digest
from freeze05 import config
from second05 import load
from retention04 import compare

HELD={"lawfinal05.py":"484af5d35e1da3336d8be17d406d3251037a99eb830e7115b10712d9e1883099",
      "factsfinal05.py":"aad36930785360c20a7c345b326898441f2727be48d2c5c0d89468a708ac5111",
      "outside05.py":"cb75b48b154013cb5cef4b1065b96d5cd9ff434f2689baad30151eb7641f000c"}
def before(root):
    cfg=config(root)
    load(root)
    d=root/"satya05b"
    return dict(settings=cfg,previous=digest(root/"satya05/locked.json"),
                files={f:digest(d/f) for f in ["training.json","focus.npz","weak.jsonl"]},
                code={f:digest(Path(__file__).with_name(f)) for f in
                     ["second05.py","focus05.py","audit05.py","exam05.py","seal05.py"]},
                exams=HELD)

def check_locked(root):
    check(read(root/"satya05b/locked.json")==before(root),"Model or code drift")

def seal(root):
    d=root/"satya05b"
    record=before(root)
    for n,h in HELD.items():
        check(digest(Path(__file__).with_name(n))==h,"Test file changed")
    report=read(d/"regression.json")
    check(compare(root/"satya04/regression.jsonl",d/"旧能力复查.tsv","0.5b")["passes_strict_retention"],
          "Old skills lost")
    for k in ("archive","law","synthetic","law_reverse","synthetic_reverse","law_delete","synthetic_delete"):
        check(report[k]["v4"]["lost"]==0 and report[k]["v4"]["newly_wrong"]==0,"0.4 regression "+k)
    check(report["first_checks"]["v5b"]["correct"]==26,"Visible control failed")
    destination=d/"locked.json"
    if not destination.exists():
        with destination.open("x") as f:
            json.dump(record,f,indent=2)
    check_locked(root)
    print(digest(destination))

if __name__=="__main__":
    seal(Path(sys.argv[1]))
