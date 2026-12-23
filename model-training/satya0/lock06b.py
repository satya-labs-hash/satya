"""Freeze the context revision, require strict retention vs both earlier versions."""
import sys,json
from pathlib import Path
from lock06 import check_locked as prior,read,check,digest
from retention04 import compare
HOLD={"freshlaw06.py":"6ac7286a1649f5abe4a6f2e0084c31015bd8e8c0f67a9368abda14cef20061ce",
      "freshfacts06.py":"d871f5e3293149d3ca1f6cf5b5393081d33dc81a0f9a96714d93eb033245fe84"}
def fingerprint(root):
    prior(root)
    files={}
    for f in ("evidence06b.py","review06b.py","classify06b.py","audit06b.py","lock06b.py","exam06.py",*HOLD):
        files[f]=digest(Path(__file__).with_name(f))
        if f in HOLD:check(files[f]==HOLD[f],"Exam changed")
    return dict(previous=digest(root/"satya06/locked.json"),files=files)
def check_locked(root):
    check(fingerprint(root)==read(root/"satya06b/locked.json"),"Changed inference code")
def seal(root):
    d=root/"satya06b"
    for k in ("old","prior","first"):
        for name,row in read(d/(k+".json")).items():
            for v in ("b","six"):
                check(not row[v]["lost"] and not row[v]["unsafe"],"Regression in "+name)
    check(compare(root/"satya04/regression.jsonl",d/"old-archive.tsv","0.6b")["passes_strict_retention"],"Lost old skills")
    f=d/"locked.json"
    if not f.exists():
        with f.open("x") as fh:json.dump(fingerprint(root),fh,indent=2)
    check_locked(root)
    print(digest(f))
if __name__=="__main__":seal(Path(sys.argv[1]))
