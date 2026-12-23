"""Evaluate the final selector against the previous frozen answers using only unlabelled context."""
import sys,csv,json
from pathlib import Path
from audit06b import run,inputs,prior,data,suites,prepare,config,older,evaluate,metrics,check,parse,attach,NAMES,safe
from final06 import final,read,digest
from reader06c import load_c,verify
from corpus05 import U

def tables(root):
    last,first=final(root)
    yield "first",data(root,first,False)
    yield "second",[(k,attach(parse(root/("satya06/final-"+k+"-raw.jsonl")),t)) for k,t in last.items()]
    yield "prior",prior(root)
    yield "old",inputs(root)

def compare(root,items):
    b=run(root,items)
    model=load_c(root);cfg=config(root);params=older(root)
    raw=[{k:r[k] for k in ("passage","question","raw","route","clauses","previous") if k in r} for r in items]
    for r,c in zip(b,prepare(root,raw),strict=True):
        y=verify(c,evaluate(c,cfg,params),dict(answer=r["new"],reason=r["reason"],sources=r["refs"],provisions=r["spans"]),model)
        refs=y["sources"]
        quotes=[c["sentences"][i-1] for i in refs]
        check(all(s in r["passage"] for s in quotes) and not (refs and y["answer"]==U),"Citation error")
        for h in y["provisions"]:
            check(c["sentences"][h["sentence"]-1][h["begin"]:h["end"]]==h["text"],"Invalid span")
        r.update(mid=r["new"],midrefs=r["refs"],midwhy=r["reason"],midspans=r["spans"],quotes=quotes,
                 new=y["answer"],reason=y["reason"],refs=refs,spans=y["provisions"])
    return b

def summary(rows):
    info=metrics(rows)
    baseline=metrics([dict(r,b=r["mid"],oldrefs=r["midrefs"],spans=r["midspans"]) for r in rows])
    info["mid"]=baseline["b"]
    if "holder" in baseline:info["mid_subject"]=baseline["holder"]
    return info

def sheet(f,rows):
    with f.open("w",encoding="utf-8-sig",newline="") as fh:
        w=csv.writer(fh,delimiter="\t")
        w.writerow("题组 编号 原文 问题 标注 0.3c 0.4 0.5 0.5b 0.6 0.6b 0.6c 0.5b路径 0.6b路径 最终路径 应引 实引 引文 标注主体 识别主体及句序 节号".split())
        for r in rows:
            w.writerow([safe(x) for x in [*(r[k] for k in ("category","id","passage","question")),
                *(NAMES[r[k]] for k in ("label","v3","v4","v5","b","six","mid","new")),r["oldwhy"],r["midwhy"],r["reason"],
                str(r["expected"]),str(r["refs"])," | ".join(r["quotes"]),r["holder"],
                " | ".join(str(t["sentence"])+" "+t["text"] for t in r["spans"])," | ".join(r["sections"])]])
def audit(root,name,sets):
    dest=root/"satya06c"
    out=[];stats={}
    for k,items in sets:
        rs=compare(root,items)
        d=summary(rs)
        print(name,k,len(rs),*[d[v]["correct"] for v in ("b","six","mid","new")],
               "losses",*[d[v]["lost"] for v in ("b","six","mid")],"unsafe",d["mid"]["unsafe"],d.get("holder",""),flush=True)
        for r in rs:
            if r["new"]!=r["label"] and (r["label"] in (r["b"],r["mid"],r["six"]) or r["mid"]==U!=r["new"]):
                print("check",r["id"],r["reason"],r["passage"][:75],r["question"][:80],flush=True)
        stats[k]=d
        out+=rs
        sheet(dest/f"{name}-{k}.tsv",rs)
    if name!="old":
        sheet(dest/f"{name}-all.tsv",out)
        sheet(dest/f"{name}-errors.tsv",[r for r in out if r["new"]!=r["label"]])
    if name=="prior":
        eleven=[r for r in out if r["v4"]==r["label"]!=r["b"]]
        sheet(dest/"11道逐题复查.tsv",eleven)
        check(len(eleven)==11 and all(r["new"]==r["label"] and r["refs"]==r["expected"] for r in eleven),"Eleven")
        stats["actor"]=summary([r for r in out if r['category']=="balanced_actor"])
        stats["statutes"]=summary([r for r in out if r["sections"]])
    (dest/(name+".json")).write_text(json.dumps(stats,indent=2))
    return out
if __name__=="__main__":
    root=Path(sys.argv[1])
    for name,sets in tables(root):
        if name!="old" or "--all" in sys.argv:audit(root,name,sets)
