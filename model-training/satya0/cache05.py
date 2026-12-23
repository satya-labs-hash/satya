"""Run the locked 0.4 reader on raw materials, without passing labels or provenance."""
import json,sys
from pathlib import Path
from cases01 import digest
from binding04 import load,original
from extract04 import extract,load as backbone
from train04 import parse

def cache(root,items,name):
    net,tok=backbone(root)
    _,_,cfg=load(root)
    data=[dict(passage=i["passage"],question=i["question"]) for i in items]
    extract(net,tok,data)
    for r,y in zip(data,original(data,cfg),strict=True):
        r["previous"]=y
    f=root/"satya05"/(name+"-raw.jsonl")
    f.write_text("".join(json.dumps(r)+"\n" for r in data))
    print(name,len(data),digest(f))
    return data

if __name__=="__main__":
    root=Path(sys.argv[1])
    cache(root,parse(root/"satya05/valid.jsonl"),"valid")
