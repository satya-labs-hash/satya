"""Trace every statutory test item to the original local US Code text; audit matched errors."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from cases01 import read_data,LABELS,digest
from check01 import read,check
from verify03 import NAMES


def argmax(it):
    choices=it["raw"][:3]
    return LABELS[choices.index(max(choices))]


def stats(rows):
    good=[r for r in rows if r["label"]!="unknown"]
    missing=[r for r in rows if r["label"]=="unknown"]
    return dict(positive=len(good),correct=sum(i["prediction"]==i["label"] for i in good),
                refused=sum(i["prediction"] in ("unknown","tie") for i in good),
                wrong=sum(i["prediction"] not in (i["label"],"unknown","tie") for i in good),
                forced_modal=sum(argmax(i)==i["label"] for i in good),
                negative=len(missing),overreach=sum(i["prediction"] in LABELS[:3] for i in missing),
                by_label={y:dict(Counter(i["prediction"] for i in rows if i["label"]==y)) for y in LABELS})


def audit(root):
    run=root/"satya03c"
    stat=root/"satya0-v1/data"
    split={s:{i["section"]:i for i in map(json.loads,(stat/(s+".jsonl")).read_text().splitlines())}
           for s in ("train","valid","test")}
    chapters=[{r["chapter"] for r in records.values()} for records in split.values()]
    check(sum(map(len,chapters))==len(set().union(*chapters)),"Shared chapter")
    for s in ("train","valid"):
        for r in read_data(run/"data",s):
            if r.get("quote"):
                check(r["quote"] in split["train"][r["section"]]["text"],"Unverified training quote")
    report=read(run/"evaluation.json")
    groups={"old":["old_law"],"dev":["law_actor","law_action"],
            "fresh":["final_law_actor","final_law_action"],
            "synthetic":["final_scope_"+k for k in ("absent","incidental","control","action")]}
    out=dict(manifest=digest(stat/"manifest.json"),release=read(stat/"manifest.json")["release"])
    trace=[]
    for mode in ("prior","first","second"):
        folder=run/"eval"/mode
        def records(name):
            return read(folder/(name+".json"))
        result={}
        for name,parts in groups.items():
            rows=[r for k in parts for r in records(k)]
            result[name]=stats(rows)
            if name in ("dev","fresh"):
                check(all(rows[i]["id"]==rows[i+1]["id"] and
                          sum(r["label"]=="unknown" for r in rows[i:i+2])==1
                          for i in range(0,len(rows),2)),"Malformed legal pair")
                passed=sum(all(j["label"]==j["prediction"] for j in rows[i:i+2])
                           for i in range(0,len(rows),2))
                check(passed==sum(report[mode]["tests"][p]["passed"] for p in parts),"Pair count")
                result[name]["pairs_correct"]=passed
            if name!="synthetic" and mode=="second":
                for r in rows:
                    if r["label"]=="unknown":
                        continue
                    section=split["test"][r["section"]]
                    q=r["quote"]
                    start=section["text"].index(q)
                    check(q in r["question"],"Source not supplied")
                    trace.append([name,r["id"],r["section"],section["chapter"],start,start+len(q),
                                  q.replace("\n"," "),NAMES[r["label"]],NAMES[r["prediction"]]])
        original=records("old_original160")
        renamed=records("old_renamed")
        hits=[r["prediction"]==r["label"] and s["prediction"]==s["label"]
              for r,s in zip(original,renamed,strict=True)]
        result["original_plus_renamed"]=sum(all(hits[i:i+4]) for i in range(0,len(hits),4))
        result["decision_changed_after_rename"]=sum(r["prediction"]!=s["prediction"]
                                                    for r,s in zip(original,renamed,strict=True))
        out[mode]=result
    check(len(trace)==108 and len({r[2] for r in trace})==108,"Expected disjoint sections")
    with (run/"法条溯源.tsv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f,delimiter="\t")
        writer.writerow(["题组","编号","节","章","起始字符","结束字符（不含）","引文","标注","模型判断"])
        writer.writerows(trace)
    (run/"audit.json").write_text(json.dumps(out,indent=2)+"\n")
    for mode in ("prior","first","second"):
        for name in groups:
            print(mode,name,{k:v for k,v in out[mode][name].items() if k!="by_label"})
        print("Paired rename passes:",out[mode]["original_plus_renamed"],
              "name-sensitive decisions:",out[mode]["decision_changed_after_rename"])


if __name__=="__main__":
    audit(Path(sys.argv[1]))
