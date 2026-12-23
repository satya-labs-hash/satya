"""Shared evaluator for earlier sets and new tests. No labels enter either reader."""
from pathlib import Path
import sys,json,csv
from collections import defaultdict,Counter
from second05 import load,evaluate
from reader05 import prepare,choose
from dev05 import stored,validate,parse
from exam05 import suites,config
from verify03 import NAMES
from verify03b import safe
from checks05 import cases
from check01 import check
from corpus05 import U

def inputs(root,replica=False):
    yield from stored(root)
    for k,gold in list(suites(root,replica).items())+[("checks",list(cases()))]:
        rows=parse(root/"satya05"/(("blind-"+k if k!="checks" else k)+"-raw.jsonl"))
        for r,t in zip(rows,gold,strict=True):
            check(r["passage"]==t["passage"] and r["question"]==t["question"],"Unmatched blind test")
            r.update(t)
        yield "first_"+k,rows
    yield "valid",validate(root)

def runset(root,rows):
    cfg=config(root)
    model=load(root)
    out=[]
    for r,c in zip(rows,prepare(root,rows),strict=True):
        first=choose(c,**cfg)
        p=evaluate(c,cfg,model)
        cites=p["sources"]
        quotes=[c["sentences"][i-1] for i in cites]
        check(all(quote in r["passage"] for quote in quotes),"Invalid quotation")
        check(not (p["answer"]==U and cites),"Unjustified citation")
        out.append(dict(**{k:r[k] for k in ["id","category","passage","question","label"]},
                        v3=c["old"]["v3"],v4=c["old"]["v4"],v5=first["answer"],v5b=p["answer"],
                        first_why=first["reason"],reason=p["reason"],
                        sections=r.get("sections",[]),expected=r.get("sources"),cited=cites,quotes=quotes,
                        v4_refs=c["old"]["refs"],v5_refs=first["sources"]))
    return out

def stats(rows):
    groups=defaultdict(list)
    for r in rows:groups[r["id"]].append(r)
    info=dict(n=len(rows),known=sum(r["label"]!=U for r in rows),groups=len(groups),
              paths=dict(Counter(r["reason"] for r in rows)))
    for version in ("v3","v4","v5","v5b"):
        correct=lambda r:r["label"]==r[version]
        info[version]=dict(correct=sum(map(correct,rows)),supported=sum(correct(r) and r["label"]!=U for r in rows),
            wrong=sum(r[version]!=r["label"] and U not in (r[version],r["label"]) for r in rows),
            unsupported=sum(r[version]!=U==r["label"] for r in rows),
            refused=sum(r[version]==U!=r["label"] for r in rows),
            groups=sum(all(map(correct,rs)) for rs in groups.values()),
            lost=sum(correct(r) and r["v5b"]!=r["label"] for r in rows),
            fixed=sum(not correct(r) and r["v5b"]==r["label"] for r in rows),
            newly_wrong=sum(r[version]==U and r["v5b"] not in (U,r["label"]) for r in rows))
        if version!="v3" and all(r["expected"] is not None for r in rows):
            key=dict(v4="v4_refs",v5="v5_refs",v5b="cited")[version]
            info[version]["supported_exact"]=sum(correct(r) and r["label"]!=U and
                                     sorted(r["expected"])==sorted(r[key]) for r in rows)
    return info

def export(dest,sets):
    with dest.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter="\t")
        w.writerow(["用途","题组","编号","节号","原文","问题","标注","0.3c","0.4","0.5","0.5b",
                    "应引用句序","实际引用句序","实际引用原文","处理路径","相对 0.4"])
        for name,rows in sets.items():
            for r in rows:
                y=r["label"]
                change=("保持正确" if r["v4"]==y else "改对") if r["v5b"]==y else (
                    "由对变错" if r["v4"]==y else "仍未答对")
                def fmt(seq):
                    return "" if seq is None else "、".join(map(str,seq)) or "无"
                w.writerow([safe(x) for x in [name,r["category"],r["id"]," | ".join(r["sections"]),
                    r["passage"],r["question"],*(NAMES[r[v]] for v in ("label","v3","v4","v5","v5b")),
                    fmt(r["expected"]),fmt(r["cited"])," | ".join(r["quotes"]),r["reason"],change]])

def previous(root,replica=False):
    dest=root/"satya05b"
    results={}
    first={}
    for name,items in inputs(root,replica):
        out=runset(root,items)
        report=stats(out)
        if name=="archive":
            export(dest/"旧能力复查.tsv",{name:out})
        if name.startswith("first_"):first[name]=out
        results[name]=report
        print(name,len(out),[report[v]["correct"] for v in ["v3","v4","v5","v5b"]],
              "lost/new errors vs 04",report["v4"]["lost"],report["v4"]["newly_wrong"],flush=True)
        bad=[r for r in out if r["v5b"]!=r["label"] and (r["v4"]==r["label"] or (
            r["v4"]==U and r["v5b"]!=U))]
        (dest/("changes-"+name+".json")).write_text(json.dumps(bad,indent=2))
    export(dest/"首次测试与再训练回看.tsv",first)
    (dest/"regression.json").write_text(json.dumps(results,indent=2))
    return results

if __name__=="__main__":
    previous(Path(sys.argv[1]),"--replica" in sys.argv)
