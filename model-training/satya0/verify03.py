"""Recompute each decision and the validation-based operating point on CPU only."""
from pathlib import Path
import csv
import sys
import json
import math
from collections import Counter
from check01 import check,read
from cases01 import LABELS,read_data,digest

NAMES={"permitted":"允许","prohibited":"禁止","required":"必须","unknown":"给定材料不足","tie":"同分"}
TESTS={"law_actor":"法典新题·换主体","law_action":"法典新题·换行为","scope_absent":"未列名",
       "scope_incidental":"只被提及","scope_action":"换行为","scope_control":"两主体均有依据",
       "old_law":"24 道旧法条题","no_preface":"旧法条·去前言","no_text":"法典新题·去引文",
       "unrelated":"法典新题·无关引文"}


def decision(v,threshold=None):
    if threshold is None:
        return (LABELS[v.index(max(v))] if v.count(max(v))==1 else "tie"),None
    top=max(v[:3])
    support=1/(1+math.exp(-max(-80,min(80,v[3]))))
    strength=support/sum(math.exp(n-top) for n in v[:3])
    if v[:3].count(top)>1 or strength<threshold:
        return "unknown",strength
    return LABELS[v[:3].index(top)],strength


def verify(root):
    folder=root/"satya03"
    cfg=read(folder/"config.json")
    progress=read(folder/"progress.json")
    report=read(folder/"evaluation.json")
    for name,expected in report["checksums"].items():
        check(digest(Path(__file__).with_name(name))==expected,"Changed evaluation program")
    check(cfg["dataset"]==digest(folder/"data/manifest01.json"),"Changed training manifest")
    check(cfg["encoder"]==digest(Path(__file__).with_name("scope03.py")),"Encoder changed")
    ds={k:read_data(folder/"data",k) for k in ("train","valid","binary")}
    prompts={k:[p for r in ds[k] for p in r["prompt"]] for k in ("train","valid")}
    for k,texts in prompts.items():
        check(len(texts)==len(set(texts)),"Duplicate "+k)
    check(not set(prompts["train"]).intersection(prompts["valid"]),"Validation leakage")
    sec={k:{r["section"] for r in ds[k] if "section" in r} for k in ("train","valid")}
    check(not sec["train"]&sec["valid"],"Section overlap")
    valid=[y for r in ds["valid"] for y in r["label"]]
    candidates=[]
    for epoch in range(1,cfg["epochs"]+1):
        v=read(folder/f"validation-{epoch}.json")
        for level in v["grid"]:
            threshold=level["threshold"]
            decisions=[decision(a,threshold)[0] for a in v["logits"]]
            check(len(decisions)==len(valid),"Bad validation length")
            hits=sum(a==b!="unknown" for a,b in zip(decisions,valid))
            errors=sum(a!=b and a!="unknown" for a,b in zip(decisions,valid))
            check(level["utility"]==hits-3*errors,"Incorrect validation utility")
            if level["coverage"]>=.75:
                candidates.append((level["utility"],-epoch,-level["false_claim"],hits,threshold))
    best=max(candidates)
    check((-best[1],best[4])==(progress["best_epoch"],report["threshold"]),"Unexpected selection")
    all_q=set(prompts["train"]+prompts["valid"])
    sources={"match":root/"satya02-match","prior":root/"satya02-repeat","new":folder}
    for k,path in sources.items():
        check(report[k]["weights"]==digest(path/"model.safetensors"),"Checkpoint changed")
    check(progress["weights"]==report["new"]["weights"] and cfg["parent"]==report["prior"]["weights"],
          "Inconsistent model lineage")
    count=0
    with (folder/"逐题对照.tsv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f,delimiter="\t")
        writer.writerow(["题组","编号","条文位置","英文输入","标准答案","0.2单次标记","0.2最终","0.3",
                         "0.3判定分数（未经概率校准）","结果"])
        for group in report["new"]["tests"]:
            rows={k:read(folder/"eval"/k/(group+".json")) for k in sources}
            for key,items in rows.items():
                stat=report[key]["tests"][group]
                size=stat["size"]
                correct=[]
                for it in items:
                    pred,strength=decision(it["raw"],report["threshold"] if key=="new" else None)
                    check(pred==it["prediction"],"Independent score disagrees")
                    if strength is not None:
                        check(abs(it["score"]-strength)<1e-6,"Incorrect operating score")
                    correct.append(it["label"]==pred)
                check(sum(correct)==stat["correct"] and
                      sum(all(correct[j:j+size]) for j in range(0,len(items),size))==stat["passed"],
                      "Wrong group counts")
                check(sum(r["label"]=="unknown" and r["prediction"] not in ("tie","unknown")
                          for r in items)==stat["false_claim"],"Wrong unsupported answer count")
            for a,b,c in zip(*rows.values(),strict=True):
                check(all((q["question"],q["label"])==(c["question"],c["label"]) for q in (a,b)),
                      "Comparisons differ")
                if group.startswith(("law_","scope_")):
                    check(c["question"] not in all_q,"Exam overlap")
                    all_q.add(c["question"])
                y=c["label"]
                result=("正确" if y==c["prediction"] else "无依据仍下结论" if y=="unknown" else
                        "有依据但没回答" if c["prediction"]=="unknown" else "性质判断错")
                text=c["question"].replace("\n"," ").replace("\t"," ")
                if text.lstrip().startswith(("=","+","-","@")):
                    text="'"+text
                writer.writerow([TESTS.get(group,group),c["id"],c.get("section",""),text,NAMES[y],
                                 *(NAMES[q["prediction"]] for q in (a,b,c)),round(c["score"],6),result])
                count+=1
    print("Checked and exported",count,"questions",progress)


if __name__=="__main__":
    verify(Path(sys.argv[1]))
