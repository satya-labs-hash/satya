"""Prepare a reusable comparison set from pre-0.4 records. No examples from the new test."""
from pathlib import Path
from check01 import read,check
from cases01 import digest,read_data
from extract04 import load,extract
from route04 import split_prompt
from binding04 import original
import evidence03
import json,sys


def prepare(root):
    path=root/"satya03c"
    dest=root/"satya04"
    net,tok=load(root)
    report=read(path/"evaluation.json")["second"]["tests"]
    base=evidence03.load(path)
    bank=[]
    raw=[]
    for name,info in report.items():
        before=read(path/"eval/readout"/(name+".json"))
        net_rows=read(path/"eval/second"/(name+".json"))
        for i,(a,b) in enumerate(zip(before,net_rows,strict=True)):
            text=b["question"]
            p,q=split_prompt(text)
            check(text.strip()==p+" "+q,"Ambiguous split "+name)
            check(a["question"]==b["question"] and a["label"]==b["label"],"Wrong baseline")
            bank.append(dict(id=b["id"],category=name,label=b["label"],size=info["size"],passage=p,
                             question=q,previous=a["prediction"],index=i))
            raw.append(b["raw"])
    extract(net,tok,bank,raw)
    check(original(bank,base)==[r["previous"] for r in bank],"Original runtime mismatched")
    # Previous validation is distinct from the regression bank and the new validation set.
    anchors=[]
    for r in read_data(path/"data","valid"):
        for text,y in zip(r["prompt"],r["label"]):
            p,q=split_prompt(text)
            anchors.append(dict(id=r["id"],category="previous_validation",passage=p,question=q,label=y))
    extract(net,tok,anchors)
    for r,old in zip(anchors,original(anchors,base)):
        r["previous"]=old
    for name,data in [("anchors",anchors),("regression",bank)]:
        f=dest/(name+".jsonl")
        f.write_text("".join(json.dumps(r)+"\n" for r in data))
        print(name,len(data),sum(r["route"]=="binding" for r in data),digest(f),flush=True)


if __name__=="__main__":
    prepare(Path(sys.argv[1]))
