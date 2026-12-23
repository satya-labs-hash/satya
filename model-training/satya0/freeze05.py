"""Freeze 0.5 before all novel test inferences. Fingerprints prevent silent re-scoring."""
from pathlib import Path
import sys,json
from check01 import check,read
from cases01 import digest
from reader05 import load05,base_load,prepare,choose
from train04 import parse
from checks05 import cases

HOLD={"holdlaw05.py":"4998459ad91ffb8b9d1e5f5a17f5114f0c8faefb897f3129c0b9cacd0b67c027",
      "holdfacts05.py":"3ff25ed94ef7e998aad31384da39c3e8eec27ec81cef583275075389dbea92c6"}
CODE=["reader05.py","corpus05.py","train05.py","language05.py","checks05.py","trainlaw05.py",
      "dev05.py","cache05.py","freeze05.py","route04.py","binding04.py","train04.py",
      "cases01.py","verify03.py","extract04.py"]
FILES=["training.json","dev.json","language.npz","train.jsonl","valid.jsonl","corpus.json",
       "checks-raw.jsonl","valid-raw.jsonl"]
def fingerprints(root):
    d=root/"satya05"
    load05(root)
    base_load(root)
    cfg=read(d/"training.json")
    check(cfg["training"]==read(d/"corpus.json"),"Wrong dataset")
    for k in ("train","valid"):
        check(cfg["training"][k]["file"]==digest(d/(k+".jsonl")),"Training set changed")
    return dict(source={n:digest(Path(__file__).with_name(n)) for n in CODE},
                base=digest(root/"satya04/selected.json"),
                inputs={n:digest(d/n) for n in FILES})

def config(root):
    path=root/"satya05/locked.json"
    lock=read(path)
    check(lock["fingerprints"]==fingerprints(root),"Frozen runtime changed")
    return lock["settings"]

def freeze(root):
    d=root/"satya05"
    dev=read(d/"dev.json")
    best=max((s for s in dev["grid"] if s["eligible"]),
             key=lambda r:(r["utility"],r["level"],r["force"]))
    check(best==dev["best"],"Wrong validation result")
    cfg=dict(level=best["level"],force_level=best["force"])
    for f,h in HOLD.items():
        check(digest(Path(__file__).with_name(f))==h,"Holdout changed")
    diagnoses=parse(d/"checks-raw.jsonl")
    scores=prepare(root,diagnoses)
    for r,p,c in zip(cases(),diagnoses,scores,strict=True):
        y=choose(c,**cfg)
        check(r["passage"]==p["passage"] and r["question"]==p["question"],"Check input changed")
        check(y["answer"]==r["label"] and y["sources"]==r["sources"],"Calibration check failed")
    record=dict(fingerprints=fingerprints(root),settings=cfg,holdouts=HOLD)
    path=d/"locked.json"
    if path.exists():
        check(read(path)==record,"Do not overwrite the frozen experiment")
    else:
        with path.open("x") as f:
            json.dump(record,f,indent=2)
    print(digest(path),cfg)

if __name__=="__main__":
    freeze(Path(sys.argv[1]))
