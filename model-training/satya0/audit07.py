"""Score paired contrasts, preserve prior losses, and keep gold out of the reader."""
from pathlib import Path
import sys,json,csv
from collections import Counter,defaultdict
from check01 import check,read
from cases01 import digest
from train04 import parse
from verify03 import NAMES
from verify03b import safe
from reader07 import state,analyze_one,review
from corpus05 import U
from ast import literal_eval

def tab(p):
    with p.open(encoding="utf-8-sig") as f:return list(csv.DictReader(f,delimiter="\t"))
def history(root):
    raw=parse(root/"satya06c/single-raw.jsonl")
    gold=tab(root/"satya06c/individual-all.tsv")
    labels={v:k for k,v in NAMES.items()}
    rows=[]
    for r,g in zip(raw,gold,strict=True):
        check(r["passage"]==g["原文"] and r["question"]==g["问题"],"Wrong single-item input")
        rows.append(dict(id=g["编号"],category=g["题组"],label=labels[g["标注"]],holder=g["标注主体"],
             sources=literal_eval(g["应引"]),sections=g["节号"].split(" | "),before=labels[g["0.6c"]],historical=labels[g["0.5b"]]))
    return raw,rows
def evaluate(state,raw,gold):
    results=[]
    for x,r in zip(raw,gold,strict=True):
        item={k:x[k] for k in ("passage","question","raw","route","clauses")}
        if "passage" in r:check(all(item[k]==r[k] for k in ("passage","question")),"Misaligned")
        c,b,old=analyze_one(item,state)
        if "before" in r:check(old["answer"]==r["before"],"Changed baseline "+r["id"])
        p=review(c,b,old,state["model"])
        src=p["sources"]
        check(not (p["answer"]==U and src),"Invalid reference")
        check(all(0<i<=len(c["sentences"]) and c["sentences"][i-1] in x["passage"] for i in src),"Missing source")
        for h in p["provisions"]:
            check(c["sentences"][h["sentence"]-1][h["begin"]:h["end"]]==h["text"],"Mismatched span")
        record={k:r.get(k) for k in ("id","category","label","kind","sections","holder","sources","historical")}
        results.append(dict(**record,passage=x["passage"],question=x["question"],before=old["answer"],oldwhy=old["reason"],
              oldrefs=old["sources"],oldspans=old["provisions"],answer=p["answer"],refs=src,
              spans=p["provisions"],assessment=p.get("assessment",{}),why=p["reason"],
              quotes=[c["sentences"][i-1] for i in src]))
    return results
def summary(rows):
    groups=defaultdict(list)
    for r in rows:groups[r["id"]].append(r)
    out=dict(n=len(rows),groups=len(groups),positive=sum(r["label"]!=U for r in rows),
             changed=sum(r["answer"]!=r["before"] for r in rows),
             lost=sum(r["before"]==r["label"]!=r["answer"] for r in rows),
             recovered=sum(r["answer"]==r["label"]!=r["before"] for r in rows),
             unsafe=sum(r["before"]==U and r["answer"] not in (r["label"],U) for r in rows),
             source_loss=sum(r["label"]!=U and r["before"]==r["label"] and r["sources"]==r["oldrefs"] and r["refs"]!=r["sources"] for r in rows))
    for v,key,span in [("before","oldrefs","oldspans"),("answer","refs","spans")]:
        pos=[r for r in rows if r["label"]!=U]
        same=lambda r:r[v]==r["label"]
        grounded=lambda r:same(r) and r[key]==r["sources"]
        exact=lambda r:r["holder"] and r["sources"] and [a["text"] for a in r[span] if a["sentence"] in r["sources"]]==[r["holder"]]
        out[v]=dict(correct=sum(map(same,rows)),paired=sum(all(map(same,g)) for g in groups.values()),
          supported=sum(map(same,pos)),unsupported=sum(r[v]!=U==r["label"] for r in rows),
          wrong=sum(not same(r) and r[v]!=U for r in pos),abstained=sum(r[v]==U for r in pos),
          grounded=sum(map(grounded,pos)),marked=sum(bool(r["holder"]) for r in pos),
          exact=sum(bool(exact(r)) for r in pos),joint=sum(bool(exact(r) and grounded(r)) for r in pos),
          kinds={k:dict(n=sum(t["kind"]==k for t in rows),correct=sum(same(t) and t["kind"]==k for t in rows)) for k in sorted({r["kind"] for r in rows if r["kind"]})})
    return out

def export(f,rows):
    with f.open("w",encoding="utf-8-sig",newline="") as fh:
        w=csv.writer(fh,delimiter="\t")
        w.writerow("题组 编号 原文 问题 标注 0.3c 0.6c 0.7 上轮判断路径 本轮判断路径 原文主体 模型定位 问题主体 主体核对 资格条件 资格核对 应引 实引 原文引文 变动 节号 题型".split())
        for r in rows:
            z=r["assessment"]
            tr={"same":"身份相符","other":"不同身份","unresolved":"未确定","supported":"满足","missing":"未证实","excluded":"不符合","not_stated":"未单独识别限制"}
            old=NAMES[r["before"]];new=NAMES[r["answer"]]
            diff="保持" if old==new else ("修正" if r["answer"]==r["label"] else "退步" if r["before"]==r["label"] else "仍错")
            w.writerow([safe(x) for x in [r["category"],r["id"],r["passage"],r["question"],NAMES[r["label"]],
                NAMES.get(r.get("v3"),""),old,new,r["oldwhy"],r["why"],r["holder"] or "",
                " | ".join(t["text"] for t in r["spans"]),z.get("asked",""),tr.get(z.get("identity"),""),
                z.get("qualification",""),tr.get(z.get("eligibility"),""),str(r["sources"]),str(r["refs"]),
                " | ".join(r["quotes"]),diff," | ".join(r["sections"] or []),r["kind"] or ""]])
def record(d,name,rows):
    res=summary(rows)
    print(name,len(rows),res["before"]["correct"],res["answer"]["correct"],
          "lost/unsafe/citation_loss",res["lost"],res["unsafe"],res["source_loss"],flush=True)
    for r in rows:
        if r["answer"]!=r["before"] and r["answer"]!=r["label"]:
            print("check",r["id"],r["why"],r["passage"][:110],r["question"][:95],flush=True)
    export(d/(name+".tsv"),rows)
    return res
def main(root,allsets):
    d=root/"satya07";st=state(root)
    raw,items=history(root)
    hist=evaluate(st,raw,items)
    info={}
    for k,rows in (("previous",hist),("stress",hist[:42]),("other",hist[42:])):
        info[k]=record(d,k,rows)
    targets={(r["passage"],r["question"]) for r in parse(d/"baseline.jsonl") if r["category"]!="other"}
    tasks=[r for r in hist if (r["passage"],r["question"]) in targets]
    info["target"]=record(d,"12道复查",tasks)
    old11=tab(root/"satya06c/11道逐题复查.tsv")
    items={(r["原文"],r["问题"]) for r in old11}
    info["previous11"]=record(d,"上一阶段11道", [r for r in hist if (r["passage"],r["question"]) in items])
    (d/"dev-results.json").write_text(json.dumps(info,indent=2))
    if allsets:
        from audit05 import inputs
        for k,rs in inputs(root):
            gold=tab(root/"satya06c"/("old-"+k+".tsv"))
            for r,g in zip(rs,gold,strict=True):
                check(r["id"]==g["编号"] and r["question"]==g["问题"] and r["passage"]==g["原文"],"Archive order changed")
                r["before"]=next(y for y in NAMES if NAMES[y]==g["0.6c"])
            result=evaluate(st,rs,rs)
            for r,s in zip(result,rs,strict=True):r["v3"]=s.get("previous")
            info[k]=record(d,"old-"+k,result)
        (d/"retention.json").write_text(json.dumps(info,indent=2))
if __name__=="__main__":main(Path(sys.argv[1]),"--all" in sys.argv)
