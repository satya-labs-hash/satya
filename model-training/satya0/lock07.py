"""Keep both historical readers and the pre-evaluation weights, routing code and inputs immutable."""
from pathlib import Path
import json,sys
from cases01 import digest
from check01 import check,read
from lock06c import check_locked as older
from audit07 import state,evaluate,record,parse
from train07 import load
from retention04 import compare
from checks07 import cases

HOLD={"holdlaw07.py":"26a069cde2505848f0343cf152cf9d5ff3649322144a90f9426ac25f9dd0b4da",
      "holdfacts07.py":"8a351777fd9ba53e7d0e3cbae04a0fa08366bac86bd84dc9548d06cb6604db4a"}
CODE="scope07 train07 relations07 reader07 classify07 audit07 baseline07 lock07 checks07 stable07 probe07".split()
def identity(root):
    d=root/"satya07"
    older(root);load(root)
    for f,h in HOLD.items():check(digest(Path(__file__).with_name(f))==h,"Held-out set changed")
    return dict(previous=digest(root/"satya06c/locked.json"),tests=HOLD,
                code={n:digest(Path(__file__).with_name(n+".py")) for n in CODE},
                files={n:digest(d/n) for n in ("relations.npz","training.json","baseline.jsonl","control-raw.jsonl","train.jsonl","dev.jsonl")})
def check_locked(root):
    check(identity(root)==read(root/"satya07/locked.json"),"Frozen 0.7 inputs changed")
def seal(root):
    d=root/"satya07"
    prior=read(d/"retention.json")
    for name,item in prior.items():
        check(not any(item[k] for k in ("lost","unsafe","source_loss")),"Regression in "+name)
    check(prior["target"]["answer"]["correct"]==12 and prior["stress"]["answer"]["joint"]==21,"Unresolved cases")
    check(prior["previous11"]["answer"]["correct"]==11,"Old regressions")
    check(compare(root/"satya04/regression.jsonl",d/"old-archive.tsv","0.7")["passes_strict_retention"],"Archive")
    control=evaluate(state(root),parse(d/"control-raw.jsonl"),list(cases()))
    record(d,"checks",control)
    check(all(t["label"]==t["answer"] and t["sources"]==t["refs"] for t in control),"Control failure")
    info=identity(root)
    p=d/"locked.json"
    if not p.exists():
        with p.open("x") as f:json.dump(info,f,indent=2)
    check_locked(root)
    print(digest(p))
if __name__=="__main__":seal(Path(sys.argv[1]))
