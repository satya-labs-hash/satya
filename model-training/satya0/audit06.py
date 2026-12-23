"""Evaluate exact answers, quotations, roles and losses per question, on identical frozen inputs."""
import sys,json,csv
from pathlib import Path
from collections import Counter,defaultdict
from check01 import check
from verify03 import NAMES
from verify03b import safe
from roles06 import load,keys
from reader06 import report,judge
from replay06 import prior,parse,attach
from audit05 import inputs,config,prepare,choose,evaluate,load as older
from corpus05 import U

def run(root,rows):
    model=load(root);cfg=config(root);old=older(root)
    raw=[{k:r[k] for k in ("passage","question","raw","route","clauses","previous") if k in r} for r in rows]
    out=[]
    for r,c in zip(rows,prepare(root,raw),strict=True):
        b=evaluate(c,cfg,old)
        pred=report(c,b,model)
        a=choose(c,**cfg)
        refs=pred["sources"]
        check(not (refs and pred["answer"]==U),"Unsupported citation")
        texts=[c["sentences"][i-1] for i in refs]
        check(all(i>0 for i in refs) and all(s in r["passage"] for s in texts),"Invalid quote")
        for h in pred["provisions"]:
            check(c["sentences"][h["sentence"]-1][h["begin"]:h["end"]]==h["text"],"Holder offset mismatch")
        out.append(dict(**{k:r[k] for k in ("id","category","passage","question","label")},
                    sections=r.get("sections",[]),expected=r.get("sources"),v3=c["old"]["v3"],v4=c["old"]["v4"],
                    v5=a["answer"],b=b["answer"],without=judge(c,b)["answer"],new=pred["answer"],
                    oldwhy=b["reason"],reason=pred["reason"],refs=refs,quotes=texts,spans=pred["provisions"],
                    holder=r.get("holder",""),oldrefs=b["sources"]))
    return out

def stats(rows):
    groups=defaultdict(list)
    for r in rows:groups[r["id"]].append(r)
    out=dict(n=len(rows),groups=len(groups),supported=sum(r["label"]!=U for r in rows))
    for k in ("v3","v4","v5","b","without","new"):
        y=lambda r:r[k]==r["label"]
        d=dict(correct=sum(map(y,rows)),whole=sum(all(map(y,g)) for g in groups.values()),
               wrong=sum(U not in (r["label"],r[k]) and not y(r) for r in rows),
               refused=sum(r[k]==U!=r["label"] for r in rows),unsupported=sum(r[k]!=U==r["label"] for r in rows),
               lost=sum(y(r) and r["new"]!=r["label"] for r in rows),
               recovered=sum(not y(r) and r["new"]==r["label"] for r in rows),
               unsafe=sum(r[k]==U and r["new"] not in (U,r["label"]) for r in rows))
        if k in ("b","new") and all(r["expected"] is not None for r in rows):
            key="oldrefs" if k=="b" else "refs"
            d["with_sources"]=sum(y(r) and r["label"]!=U and sorted(r["expected"])==sorted(r[key]) for r in rows)
        out[k]=d
    spans=[r for r in rows if r["holder"] and r["label"]!=U]
    if spans:
        out["holder"]=dict(n=len(spans),exact=0,normalized=0,absent=0,joint=0)
        for r in spans:
            hs=[s["text"] for s in r["spans"] if s["sentence"] in r["expected"]]
            out["holder"]["exact"]+=int(hs==[r["holder"]])
            norm=[keys(h) for h in hs]==[keys(r["holder"])]
            out["holder"]["normalized"]+=int(norm)
            out["holder"]["absent"]+=int(not hs)
            out["holder"]["joint"]+=int(norm and r["new"]==r["label"] and sorted(r["expected"])==r["refs"])
    return out

def sheet(file,rows):
    with file.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter="\t")
        w.writerow("题组 编号 原文 问题 标注 0.3c 0.4 0.5 0.5b 关闭新网络 0.6 原处理 新处理 应引 实引 引文 标注主体 识别主体及所在句 节号".split())
        for r in rows:
            w.writerow([safe(x) for x in [*(r[k] for k in ("category","id","passage","question")),
                *(NAMES[r[k]] for k in ("label","v3","v4","v5","b","without","new")),r["oldwhy"],r["reason"],
                str(r["expected"]),str(r["refs"])," | ".join(r["quotes"]),r["holder"],
                " | ".join(str(t["sentence"])+" "+t["text"] for t in r["spans"])," | ".join(r["sections"])]])

def calculate(root,sets,name):
    dest=root/"satya06"
    stats_by={};out=[]
    for k,rows in sets:
        items=run(root,rows);d=stats(items);stats_by[k]=d
        print(k,d["n"],*[d[v]["correct"] for v in ("v4","b","without","new")],
              "lost",d["b"]["lost"],"unsafe",d["b"]["unsafe"],d.get("holder",""),flush=True)
        for r in items:
            if r["new"]!=r["label"] and (r["b"] in (U,r["label"]) and r["b"]!=r["new"] or r["v4"]==r["label"] and name=="prior"):
                print("check",r["id"],r["label"],r["b"],r["new"],r["reason"],r["passage"][:160],r["question"][:120],flush=True)
        out+=items
        sheet(dest/(name+"-"+k+".tsv"),items)
    (dest/(name+".json")).write_text(json.dumps(stats_by,indent=2))
    if name=="prior":
        changed=[r for r in out if r["v4"]==r["label"]!=r["b"]]
        sheet(dest/"11道逐题复查.tsv",changed)
        print("11 changes, keys+citations correct",sum(r["new"]==r["label"] and r["refs"]==sorted(r["expected"]) for r in changed))
        sheet(dest/"206道复查.tsv",out)
        print("actor",stats([r for r in out if r["category"]=="balanced_actor"])["new"])
    return out

if __name__=="__main__":
    root=Path(sys.argv[1])
    if "prior" in sys.argv:calculate(root,prior(root),"prior")
    if "archive" in sys.argv:calculate(root,inputs(root),"old")
