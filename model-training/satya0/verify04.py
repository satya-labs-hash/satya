"""CPU replay and per-family acceptance checks for the frozen extension."""
import sys,csv,json
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from cases01 import digest
from check01 import read,check
from verify03 import NAMES
from verify03b import FINAL,OLD,TESTS,safe
from exam04 import LOCK,EXAMS,test_rows
from binding04 import decision_rows,load,original
from route04 import analyze
from train04 import parse

def infer(rows,reader):
    params,threshold,cfg=reader
    for r in rows:
        _,clauses,route=analyze(r["passage"],r["question"])
        check(clauses==[(c["sentence"],c["text"]) for c in r["clauses"]] and route==r["route"],"Parser mismatch")
    base=original(rows,cfg)
    check(base==[r["previous"] for r in rows],"Base output drift")
    result=decision_rows(rows,params,threshold,base)
    out=[]
    for r,p in zip(rows,result,strict=True):
        chosen=[r["clauses"][i] for i in p["chosen"]]
        ref=sorted({c["sentence"] for c in chosen})
        texts=[c["text"] for c in chosen]
        check(all(q in r["passage"] for q in texts),"Fabricated reference")
        if p["reason"]=="different_directions":
            check(p["prediction"]=="unknown" and len(chosen)>1,"Conflict handling")
        if r["route"]!="binding":
            check(p["prediction"]==r["previous"] and not chosen,"Fallback mismatch")
        out.append(dict(r,**p,cited=ref,quotes_returned=texts))
    return out

def accurate(row,version):
    return row[version]==row["label"]

def grounded(r):
    return (r["route"]=="binding" and accurate(r,"prediction") and
            sorted(r["sources"])==r["cited"] and (r["label"]!="unknown" or
            r["reason"]==("different_directions" if r["sources"] else "no_matching_provision")))

def counts(rows,version):
    known=[r for r in rows if r["label"]!="unknown"]
    missing=[r for r in rows if r["label"]=="unknown"]
    return dict(correct=sum(accurate(r,version) for r in rows),
                supported=sum(accurate(r,version) for r in known),
                refused=sum(r[version]=="unknown" for r in known),
                wrong=sum(r[version] not in (r["label"],"unknown") for r in known),
                overreach=sum(r[version]!="unknown" for r in missing))

def summarize(rows,truth=False,blocks=0):
    info=dict(n=len(rows),known=sum(i["label"]!="unknown" for i in rows),
              old=counts(rows,"previous"),new=counts(rows,"prediction"),
              regained=sum(accurate(r,"prediction") and not accurate(r,"previous") for r in rows),
              lost=sum(not accurate(r,"prediction") and accurate(r,"previous") for r in rows),
              routes=dict(Counter(r["route"] for r in rows)))
    if blocks:
        if truth:
            groups=defaultdict(list)
            for r in rows:
                groups[r["id"]].append(r)
            sets=list(groups.values())
        else:
            sets=[rows[j:j+blocks] for j in range(0,len(rows),blocks)]
        check(all(len(g)==blocks for g in sets),"Incomplete group")
        info.update(groups=len(sets),previous_groups=sum(all(accurate(i,"previous") for i in g) for g in sets),
                    groups_correct=sum(all(accurate(i,"prediction") for i in g) for g in sets))
        if truth:
            info["groups_grounded"]=sum(all(grounded(i) for i in g) for g in sets)
    if truth:
        info.update(grounded=sum(grounded(r) for r in rows),
            valid_citation=sum(grounded(r) and r["label"]!="unknown" for r in rows),
            correctly_identified_conflicts=sum(grounded(r) and r["label"]=="unknown" and bool(r["sources"]) for r in rows))
    return info

def verify_selection(root,reader):
    d=root/"satya04"
    s=read(d/"selected.json")
    sel=read(d/"selection.json")
    valid=[]
    for r in sel["grid"]:
        ok=(r["old"]["correct"]>=sel["previous_correct"] and r["old"]["overreach"]<=sel["previous_overreach"]
            and r["gap"]["overreach"]<=sel["max_gap"] and r["gap"]["supported"]>=sel["min_gap"])
        v=r["validation"]
        check(r["utility"]==v["grounded"]-3*(v["overreach"]+v["wrong"]) and ok==r["eligible"],"Grid error")
        if ok:
            valid.append((r["utility"],r["old"]["correct"],-r["old"]["overreach"],r["threshold"],-r["epoch"]))
    check(max(valid)==(s["utility"],s["old"]["correct"],-s["old"]["overreach"],s["threshold"],-s["epoch"]),"Selection")
    for k in ("train","valid"):
        check(s["inputs"][k]==digest(d/(k+"-encoded.jsonl")) and s["gap_hashes"][k]==digest(d/f"gap-{k}.jsonl"),"Inputs")
    check(s["anchor_hash"]==digest(d/"anchors.jsonl") and s["rehearsal"]==digest(d/"rehearsal.jsonl"),"Anchors")
    anchors=parse(d/"anchors.jsonl")
    gap=parse(d/"gap-valid.jsonl")
    dev=parse(d/"valid-encoded.jsonl")+gap
    for r,b in zip(dev,original(dev,reader[2]),strict=True):
        r["previous"]=b
    for key,items in (("validation",dev),("gap",gap),("old",anchors)):
        result=infer(items,reader)
        record=counts(result,"prediction")
        stored=s[key]
        check(stored["known"]-stored["supported"]-stored["wrong"]==record.pop("refused"),"Abstentions")
        check(all(stored[k]==v for k,v in record.items()),"Stored scores differ "+key)
        if key!="old":
            check(sum(grounded(r) for r in result)==s[key]["grounded"],"Grounding error")
    return s

def export(path,rows):
    with path.open("w",encoding="utf-8-sig",newline="") as file:
        w=csv.writer(file,delimiter="\t")
        w.writerow(["用途","题组","编号","法典节号（原顺序）","原文","问题","标注","0.3c","0.4","答案变化",
                    "应引用句序","实际引用句序","实际引用片段","结论与出处均对","处理方式"])
        for r in rows:
            y=r["label"]
            old=r["previous"]
            pred=r["prediction"]
            status=("原先对现在错" if old==y and pred!=y else "原先错现在对" if old!=y and pred==y else
                    "保持正确" if y==pred else "仍有错误")
            seq=lambda ids:"、".join(map(str,ids)) or "无"
            w.writerow([safe(a) for a in [r["set"],r["category"],r["id"]," | ".join(r.get("sections",[])),
                        r["passage"],r["question"],NAMES[y],NAMES[old],NAMES[pred],status,
                        seq(r["sources"]) if "sources" in r else "",seq(r["cited"])," | ".join(r["quotes_returned"]),
                        ("是" if grounded(r) else "否") if "sources" in r else "",r["reason"]]])

def run(root,replica=False):
    d=root/"satya04"
    if not replica:
        check(digest(d/"selected.json")==LOCK,"Model has changed since independent test")
    reader=load(root)
    s=verify_selection(root,reader)
    report=dict(selected=digest(d/"selected.json"),tests=EXAMS,regression={},fresh={},by_category={})
    prior=read(root/"satya03c/final.json")
    archive=infer(parse(d/"regression.jsonl"),reader)
    for k,old in prior["tests"].items():
        rows=[r for r in archive if r["category"]==k]
        result=summarize(rows,blocks=old["size"])
        check(result["old"]["correct"]==old["correct"] and result["previous_groups"]==old["passed"],k+" legacy")
        result["passed_guard"]=(result["new"]["correct"]>=old["correct"] and
            result["groups_correct"]>=old["passed"] and result["new"]["overreach"]<=old["false_claim"])
        report["regression"][k]=result
    report["all_old"]=summarize(archive)
    pairs=[[r for r in archive if r["category"]==k] for k in ("old_original160","old_renamed")]
    for mode in ("previous","prediction"):
        paired=[accurate(a,mode) and accurate(b,mode) for a,b in zip(*pairs,strict=True)]
        report[mode+"_names"]=dict(all_eight=sum(all(paired[j:j+4]) for j in range(0,len(paired),4)),
                 changed=sum(a[mode]!=b[mode] for a,b in zip(*pairs,strict=True)))
    for r in archive:
        r["set"]="旧题复查"
    groups={}
    for name,gold in test_rows(root).items():
        rows=infer(parse(d/("exam-"+name+".jsonl")),reader)
        for q,r in zip(gold,rows,strict=True):
            check(q["passage"]==r["passage"] and q["question"]==r["question"],"Unmatched text")
            r.update(q)
            r["set"]=name
        groups[name]=rows
        result=summarize(rows,True,0 if name.endswith("_delete") else 4)
        if name.endswith("_reverse"):
            ref=groups[name.split("_")[0]]
            result["changed"]=sum(a["prediction"]!=b["prediction"] for a,b in zip(ref,rows,strict=True))
            result["both_correct"]=sum(accurate(a,"prediction") and accurate(b,"prediction") for a,b in zip(ref,rows,strict=True))
        report["fresh"][name]=result
        print(name,result,flush=True)
    for cat in sorted({x["category"] for x in groups["synthetic"]}):
        report["by_category"][cat]=summarize([r for r in groups["synthetic"] if r["category"]==cat],True,4)
    print("regression",report["all_old"],report["prediction_names"])
    print("Guard failures",[n for n,r in report["regression"].items() if not r["passed_guard"]])
    (d/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    export(d/"独立验收.tsv",groups["law"]+groups["synthetic"])
    export(d/"旧能力复查.tsv",archive)
    export(d/"换序与删除依据.tsv",[r for name,items in groups.items() if "_" in name for r in items])
    export(d/"旧题退步明细.tsv",[r for r in archive if r["label"]==r["previous"]!=r["prediction"]])
    check(all(r["passed_guard"] for r in report["regression"].values()),"Regression failed; do not promote")

if __name__=="__main__":
    run(Path(sys.argv[1]),"--replica" in sys.argv)
