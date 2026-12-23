"""Compare the contextual revision to both previous readers, with strict local regression checks."""
import sys,json,csv
from pathlib import Path
from collections import defaultdict
from audit06 import inputs,prepare,config,older,load,choose,evaluate,stats,NAMES,safe,U,check
from replay06 import prior,parse,attach
from exam06 import suites,data,check_locked
from reader06 import report,judge
from review06b import refine

def run(root,rows):
    model=load(root);cfg=config(root);old=older(root)
    raw=[{k:r[k] for k in ("passage","question","raw","route","clauses","previous") if k in r} for r in rows]
    out=[]
    for r,c in zip(rows,prepare(root,raw),strict=True):
        b=evaluate(c,cfg,old)
        v=report(c,b,model)
        p=refine(c,b,v,model)
        refs=p["sources"]
        quotes=[c["sentences"][i-1] for i in refs]
        check(all(x in r["passage"] for x in quotes) and not (p["answer"]==U and refs),"Unexpected reference")
        out.append(dict(**{k:r[k] for k in ("id","category","passage","question","label")},
          sections=r.get("sections",[]),expected=r.get("sources"),holder=r.get("holder",""),v3=c["old"]["v3"],
          v4=c["old"]["v4"],v5=choose(c,**cfg)["answer"],b=b["answer"],oldwhy=b["reason"],oldrefs=b["sources"],
          without=judge(c,b)["answer"],six=v["answer"],sixwhy=v["reason"],sixrefs=v["sources"],new=p["answer"],
          reason=p["reason"],refs=refs,quotes=quotes,spans=v["provisions"]))
    return out
def metrics(rows):
    d=stats(rows)
    d["six"]=stats([dict(r,b=r["six"],oldrefs=r["sixrefs"]) for r in rows])["b"]
    return d
def sheet(f,rows):
    with f.open("w",encoding="utf-8-sig",newline="") as fh:
        w=csv.writer(fh,delimiter="\t")
        w.writerow("题组 编号 原文 问题 标注 0.3c 0.4 0.5 0.5b 0.6 0.6b 0.5b路径 0.6路径 本次路径 应引 实引 引文 标注主体 识别主体及句序 节号".split())
        for r in rows:
            w.writerow([safe(x) for x in [*(r[k] for k in ("category","id","passage","question")),
                *(NAMES[r[k]] for k in ("label","v3","v4","v5","b","six","new")),r["oldwhy"],r["sixwhy"],r["reason"],
                str(r["expected"]),str(r["refs"])," | ".join(r["quotes"]),r["holder"],
                " | ".join(str(t["sentence"])+" "+t["text"] for t in r["spans"])," | ".join(r["sections"])]])
def recount(root,sets,name):
    d=root/"satya06b";d.mkdir(exist_ok=True)
    allrows=[];summary={}
    for key,rs in sets:
        items=run(root,rs)
        info=metrics(items);summary[key]=info
        print(name,key,len(items),*[info[k]["correct"] for k in ("b","six","new")],
              "lost",info["b"]["lost"],info["six"]["lost"],"unsafe",info["b"]["unsafe"],info["six"]["unsafe"],flush=True)
        for r in items:
            if r["new"]!=r["label"] and (r["label"] in (r["six"],r["b"]) or r["six"]==U!=r["new"]):
                print("check",r["id"],r["reason"],r["passage"][:100],r["question"][:100],flush=True)
        allrows+=items
        sheet(d/(name+"-"+key+".tsv"),items)
    if name=="prior":
        lost=[r for r in allrows if r["v4"]==r["label"]!=r["b"]]
        check(len(lost)==11 and all(r["new"]==r["label"] and r["expected"]==r["refs"] for r in lost),"11 examples")
        sheet(d/"11道逐题复查.tsv",lost)
        summary["actor"]=metrics([r for r in allrows if r["category"]=="balanced_actor"])
        summary["statute"]=metrics([r for r in allrows if r["sections"]])
    if name in ("prior","first","final"):
        sheet(d/(name+"-complete.tsv"),allrows)
        sheet(d/(name+"-misses.tsv"),[r for r in allrows if r["new"]!=r["label"]])
        sheet(d/(name+"-losses.tsv"),[r for r in allrows if r["new"]!=r["label"]==r["b"]])
    (d/(name+".json")).write_text(json.dumps(summary,indent=2))
    return allrows

if __name__=="__main__":
    root=Path(sys.argv[1])
    check_locked(root)
    recount(root,data(root,suites(root),False),"first")
    recount(root,prior(root),"prior")
    if "--all" in sys.argv:recount(root,inputs(root),"old")
