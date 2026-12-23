"""Rebuild raw scores locally. Only text is passed to the frozen backbone."""
from pathlib import Path
import csv,sys,json
from cases01 import digest
from check01 import check
from train04 import parse
from binding04 import load,original

def capture(root,items,name):
    from extract04 import extract,load as backbone
    d=root/"satya06"
    d.mkdir(exist_ok=True)
    data=[dict(passage=t["passage"],question=t["question"]) for t in items]
    extract(*backbone(root),data)
    for r,y in zip(data,original(data,load(root)[2]),strict=True):
        r["previous"]=y
    f=d/(name+"-raw.jsonl")
    f.write_text("".join(json.dumps(r)+"\n" for r in data))
    print(name,len(data),digest(f),flush=True)
    return data

def attach(raw,tests):
    for r,t in zip(raw,tests,strict=True):
        check(all(r[k]==t[k] for k in ("question","passage")),"Input mismatch")
        r.update(t)
    return raw

def prior(root):
    from final05 import fresh
    from balanced05 import cases
    for k,tests in {**fresh(root),"balanced":cases(root)}.items():
        path=root/"satya05"/(("" if k=="balanced" else "final-")+k+"-raw.jsonl")
        yield k,attach(parse(path),tests)

def changes(root):
    from audit05 import runset,NAMES
    with (root/"satya05b/所有新题退步记录.tsv").open(encoding="utf-8-sig") as f:
        old=list(csv.DictReader(f,delimiter="\t"))
    data=[dict(passage=t["原文"],question=t["问题"],id=t["编号"],category=t["题组"],
               label=next(k for k,v in NAMES.items() if v==t["标注"])) for t in old]
    raw=capture(root,data,"eleven")
    result=runset(root,attach(raw,data))
    for r,t in zip(result,old,strict=True):
        check(all(NAMES[r[k]]==t[v] for k,v in zip(("v4","v5","v5b"),("0.4","0.5","0.5b"))),"Replay drift")
        print(r["id"],r["v4"],r["first_why"],r["reason"])
    (root/"satya06/replayed.json").write_text(json.dumps(result,indent=2))

if __name__=="__main__":
    changes(Path(sys.argv[1]))
