"""Run the frozen model on intact documents and individual candidate sentences."""
import sys,json
from pathlib import Path
import numpy as np
import mlx.core as mx
import scope03
from check01 import read,check
from cases01 import digest
from train import log_json
import corpus04
from route04 import analyze,local_text

def load(root):
    mx.set_cache_limit(128*1024*1024)
    path=root/"satya03c"
    fingerprint=read(path/"progress.json")["weights"]
    check(fingerprint==digest(path/"model.safetensors"),"Base changed")
    return scope03.load(path)

def infer(net,t,inputs):
    if not inputs:
        return []
    unique=list(dict.fromkeys(inputs))
    index=sorted(range(len(unique)),key=lambda i:len(unique[i]))
    raw={}
    for j in range(0,len(index),2048):
        texts=[unique[k] for k in index[j:j+2048]]
        scores=scope03.predict(net,scope03.vectors(texts,t),t)
        raw.update(zip(texts,scores.tolist(),strict=True))
    return [raw[text] for text in inputs]

def extract(net,t,items,previous=None):
    texts=[]
    for row in items:
        p,q=row["passage"],row["question"]
        _,clauses,route=analyze(p,q)
        row["route"]=route
        row["clauses"]=[dict(sentence=n,text=clause) for n,clause in clauses]
        if route=="binding":
            texts.extend(local_text(c,q) for _,c in clauses)
    if previous is None:
        previous=infer(net,t,[i["passage"]+" "+i["question"] for i in items])
    scores=iter(infer(net,t,texts))
    for it,raw in zip(items,previous,strict=True):
        it["raw"]=raw
        if it["route"]=="binding":
            for cand in it["clauses"]:
                cand["raw"]=next(scores)
    assert next(scores,None) is None
    return items

def build(root):
    dest=root/"satya04"
    net,t=load(root)
    metadata={"base":digest(root/"satya03c/model.safetensors"),
              "router":digest(Path(__file__).with_name("route04.py")),
              "source":digest(dest/"data/manifest.json")}
    for name in ("valid","train"):
        data=corpus04.rows(root,name)
        print("Encoding",name,len(data),flush=True)
        extract(net,t,data)
        f=dest/(name+"-encoded.jsonl")
        f.write_text("".join(json.dumps(r)+"\n" for r in data))
        metadata[name]=digest(f)
        print("saved",name,metadata[name],flush=True)
    log_json(dest/"features.json",metadata)


if __name__=="__main__":
    build(Path(sys.argv[1]))
