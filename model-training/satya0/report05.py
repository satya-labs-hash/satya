"""Test-locked summary. Never pool the two new tests with development or archive questions."""
import json,sys
from pathlib import Path
from collections import Counter,defaultdict
from check01 import read,check
from verify05 import readtable,write,tally,NO,VERSIONS
from cases01 import digest
from seal05 import check_locked

def summarize(root):
    check_locked(root)
    d=root/"satya05b"
    raw=readtable(d/"全新独立验收.tsv")
    extra=readtable(d/"三类规定等量复测.tsv")
    legal=[r for r in raw if r["用途"]!="facts"]+extra
    facts=[r for r in raw if r["用途"]=="facts"]
    check(len(legal)==126 and len(facts)==80,"Size mismatch")
    check(len(set((r["原文"],r["问题"]) for r in raw+extra))==206,"Duplicate question")
    sts=tally(legal)
    members=[read(d/"final.json")[name] for name in ("law","outside")]+[read(d/"balanced.json")]
    for k in VERSIONS:
        for n,v in list(sts[k].items()):
            check(sum(h[k][n] for h in members)==v,"Independent recount mismatch")
        if k!="v3":
            sts[k]["with_reference"]=sum(h[k]["supported_exact"] for h in members)
    firms=defaultdict(list)
    for r in extra:
        firms[r["编号"]].append(r)
    matching=[]
    groups={}
    for k,v in firms.items():
        check(len(v)==2 and v[0]["原文"]==v[1]["原文"] and (v[0]["标注"]==NO)!=(v[1]["标注"]==NO),
              "Unmatched pair")
        hit,miss=sorted(v,key=lambda r:r["标注"]==NO)
        tp="只换主体" if hit["题组"]=="balanced_actor" else "只换行为"
        ok=lambda col:"两问都对" if all(t[col]==t["标注"] for t in v) else "有误"
        matching.append(dict(变化=tp,编号=k,节号=hit["节号"],原文=hit["原文"],有依据的问题=hit["问题"],
            应答=hit["标注"],实际回答=hit["0.5b"],依据不足的问题=miss["问题"],变更后回答=miss["0.5b"],
            旧版两问=ok("0.4"),新版两问=ok("0.5b"),变更后处理方式=miss["处理路径"]))
    for t in ("只换主体","只换行为"):
        items=[m for m in matching if m["变化"]==t]
        groups[t]=dict(n=len(items),before=sum(x["旧版两问"]=="两问都对" for x in items),
                       now=sum(x["新版两问"]=="两问都对" for x in items),
                       false=sum(x["变更后回答"]!=NO for x in items))
    write(d/"只换主体或行为.tsv",sorted(matching,key=lambda m:m["变化"]))
    write(d/"全部新题.tsv",raw+extra)
    write(d/"全部新题错误.tsv",[r for r in raw+extra if r["标注"]!=r["0.5b"]])
    write(d/"所有新题退步记录.tsv",[r for r in raw+extra if r["标注"]==r["0.4"]!=r["0.5b"]])
    report=dict(legal=sts,synthetic=tally(facts),n=len(legal),questions=len(raw+extra),
        supported=sum(r["标注"]!=NO for r in legal),sections=len({s for r in legal for s in r["节号"].split(" | ")}),
        transfers=groups,changed_by_second_pass=sum(r["0.5"]!=r["0.5b"] for r in legal),
        paths=Counter(r["处理路径"] for r in legal),sha=digest(d/"locked.json"))
    (d/"summary.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(report)
if __name__=="__main__":
    summarize(Path(sys.argv[1]))
