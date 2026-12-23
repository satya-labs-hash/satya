"""Independent CPU replay of the calibrated model, matched comparisons and source checks."""
import csv
import sys
from pathlib import Path
from collections import Counter
import json
import numpy as np
from cases01 import LABELS,digest
from check01 import read,check
from verify03 import NAMES,TESTS,decision
from verify03b import FINAL,OLD,verify,safe,counts
from audit03 import audit,stats
import evidence03 as ev

FROZEN="b4eeea0cac4f8612e7b107fdd7e7c042a464c0727166bbbf5c349f87f55d83a9"


def score(rows,cfg):
    desc=[ev.describe(r["question"]) for r in rows]
    post=ev.apply(desc,[r["raw"] for r in rows],cfg)
    levels=ev.thresholds(desc,cfg)
    output=[]
    for r,v,level in zip(rows,post,levels,strict=True):
        answer,strength=decision(v.tolist(),level)
        output.append(dict(r,raw=v.tolist(),prediction=answer,score=strength,threshold=level))
    return output


def run(root,replica=False):
    folder=root/"satya03c"
    verify(root,True)
    audit(root)
    cfg=ev.load(folder)
    frozen=digest(folder/"calibration.json")
    if not replica:
        check(frozen==FROZEN,"Different readout than the one locked before evaluation")
    check(cfg["source"]==digest(Path(__file__).with_name("calibrate03.py")),"Calibration changed")
    check(cfg["extra"]==digest(folder/"near.json"),"Changed supplemental readout data")
    extra=read(folder/"near.json")
    check(extra["code"]==digest(Path(__file__).with_name("near03.py")),"Controls changed")
    check(cfg["validation"]==digest(folder/"data/valid.jsonl"),"Calibration input changed")
    valid=[r for r in cfg["validation_grid"] if min(r["coverage"],r["statute_coverage"])>=.75]
    best=max(valid,key=lambda r:(r["utility"],-r["errors"],r["threshold"]))
    check(best==cfg["selection"] and best["threshold"]==cfg["threshold"],"Selection mismatch")
    prior=read(folder/"evaluation.json")
    prompts={r["prompt"] for r in extra["examples"]}
    post={}
    dest=folder/"eval/readout"
    dest.mkdir(exist_ok=True)
    comparisons=[]
    for key in sorted(prior["second"]["tests"],key=lambda name:name not in FINAL):
        before,network=(read(folder/"eval"/v/(key+".json")) for v in ("prior","second"))
        rows=score(network,cfg)
        if key in FINAL:
            check(not any(i["question"] in prompts for i in rows),"Calibration overlap")
        size=prior["second"]["tests"][key]["size"]
        stat=counts([r["label"] for r in rows],[r["prediction"] for r in rows])
        stat.update(size=size,groups=len(rows)//size,
                    passed=sum(all(j["label"]==j["prediction"] for j in rows[i:i+size])
                               for i in range(0,len(rows),size)))
        post[key]=stat
        (dest/(key+".json")).write_text(json.dumps(rows,indent=2)+"\n")
        title=FINAL.get(key) or TESTS.get(key) or OLD.get(key.removeprefix("old_"),key)
        for i,(a,b,c) in enumerate(zip(before,network,rows,strict=True)):
            y=c["label"]
            result=("正确" if y==c["prediction"] else "无依据仍下结论" if y=="unknown" else
                    "有依据但没回答" if c["prediction"]=="unknown" else "性质判断错")
            comparisons.append(["最终独立题" if key in FINAL else "回归题",title,safe(c["id"]),1+i%size,
                             safe(c.get("section")),safe(c["question"]),NAMES[y],NAMES[a["prediction"]],
                             NAMES[b["prediction"]],NAMES[c["prediction"]],result,
                             round(c["score"],6),c["threshold"]])
    with (folder/"最终逐题对照.tsv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f,delimiter="\t")
        writer.writerow(["用途","题组","编号","组内题号","条文位置","英文输入","标注","0.2 最终",
                         "0.3c 神经网络","0.3c 含校准层","0.3c 含校准层结果","分数（非概率）","门槛"])
        writer.writerows(comparisons)
    groups={"old":["old_law"],"dev":["law_actor","law_action"],
            "fresh":["final_law_actor","final_law_action"],
            "synthetic":["final_scope_"+s for s in ("absent","incidental","action","control")]}
    outcomes={}
    labels={}
    for key,parts in groups.items():
        rows=[r for p in parts for r in read(dest/(p+".json"))]
        outcomes[key]=stats(rows)
        outcomes[key]["whole"]=sum(post[p]["passed"] for p in parts)
        labels.update({r["section"]:NAMES[r["prediction"]] for r in rows
                       if r.get("section") and r["label"]!="unknown"})
    with (folder/"法条溯源.tsv").open(encoding="utf-8-sig") as f:
        header,*records=csv.reader(f,delimiter="\t")
    check(len(labels)==len(records)==108,"Incomplete source table")
    with (folder/"最终法条溯源.tsv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f,delimiter="\t")
        writer.writerow(header[:-1]+["0.3c 神经网络","0.3c 含校准层"])
        writer.writerows([r+[labels[r[2]]] for r in records])
    names=read(dest/"old_renamed.json")
    original=read(dest/"old_original160.json")
    same=[a["label"]==a["prediction"] and b["label"]==b["prediction"]
          for a,b in zip(names,original,strict=True)]
    rename=dict(whole=sum(all(same[i:i+4]) for i in range(0,len(same),4)),
                changed=sum(a["prediction"]!=b["prediction"] for a,b in zip(names,original,strict=True)))
    framing=read(folder/"framing.json")["second"]
    original=score(framing["original"]["rows"],cfg)
    check([r["prediction"] for r in original]==[r["prediction"] for r in read(dest/"old_law.json")],
          "Separate inference disagreed on original")
    frames={}
    check(framing["weights"]==cfg["model"],"Experimental model changed")
    for k,g in framing.items():
        if k=="weights":
            continue
        items=score(g["rows"],cfg)
        frames[k]=dict(correct=sum(a["label"]==a["prediction"] for a in items),
                       changed=sum(a["prediction"]!=b["prediction"] for a,b in zip(original,items)))
    result=dict(model=cfg["model"],readout=frozen,aggregate=outcomes,tests=post,framing=frames,rename=rename,
                independent=sum(r[0]=="最终独立题" for r in comparisons),rows=len(comparisons))
    (folder/"final.json").write_text(json.dumps(result,indent=2)+"\n")
    print("Final readout",outcomes,rename,frames,"independent questions",result["independent"])


if __name__=="__main__":
    run(Path(sys.argv[1]),"--replica" in sys.argv[2:])
