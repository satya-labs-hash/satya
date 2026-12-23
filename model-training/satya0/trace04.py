"""Separate ranking, grounding and force. Forcing a choice is diagnostic only."""
import csv,json,sys
from pathlib import Path
from collections import Counter
import numpy as np
from cases01 import LABELS
from verify03 import NAMES
from verify04 import load,parse,infer,test_rows,check,grounded

def run(root):
    reader=load(root)
    dest=root/"satya04"
    tests=test_rows(root)
    sources={r["section"]:r["text"] for r in map(json.loads,(root/"satya0-v1/data/test.jsonl").read_text().splitlines())}
    rows=infer(parse(dest/"exam-law.jsonl"),reader)
    results=Counter()
    trace=[]
    for pred,r in zip(rows,tests["law"],strict=True):
        check(pred["passage"]==r["passage"] and pred["question"]==r["question"],"Prompt mismatch")
        expected=r["sources"]
        predicted=pred["prediction"]
        kind=r["label"]
        ref=expected[0] if expected else None
        best=None
        top=None
        picked=None
        if pred["route"]=="binding":
            order=sorted(range(len(pred["scores"])),key=lambda i:-pred["scores"][i][0])
            j=order[0]
            tied=(len(order)>1 and pred["scores"][order[1]][0]==pred["scores"][j][0])
            if not tied:
                best=pred["clauses"][j]["sentence"]
                top=pred["scores"][j][0]
                picked=LABELS[np.argmax(pred["scores"][j][1:])]
            if ref:
                results["with_support_routed"]+=1
                results["top_sentence_correct"]+=int(best==ref)
                results["top_and_force_correct_if_forced"]+=int(best==ref and picked==kind)
                results["top_and_force_correct_but_abstained"]+=int(best==ref and picked==kind and predicted=="unknown")
                results["top_correct_force_wrong"]+=int(best==ref and picked!=kind)
                results["top_correct_refused"]+=int(best==ref and predicted=="unknown")
        if ref:
            results["supported"]+=1
            results["all_correct"]+=int(predicted==kind)
            results["correct_with_reference"]+=int(grounded(dict(pred,**r)))
            results["correct_without_reference"]+=int(predicted==kind and not pred["cited"])
            results["correct_with_wrong_reference"]+=int(predicted==kind and bool(pred["cited"]) and pred["cited"]!=expected)
            results["wrong_modality"]+=int(predicted not in ("unknown",kind))
            results["abstained"]+=int(predicted=="unknown")
            results["abstained_but_top_right"]+=int(predicted=="unknown" and best==ref)
        else:
            results["unsupported"]+=1
            results["false_claim"]+=int(predicted!="unknown")
        sentence=lambda k: r["sections"][k-1] if k else ""
        refs=" | ".join(sentence(k) for k in pred["cited"])
        trace.append([r["id"],r["question"],NAMES[kind],sentence(ref),sentence(best),
                      round(top,7) if top is not None else "",NAMES.get(picked,""),NAMES[predicted],refs,
                      pred["reason"],r["passage"]])
    with (dest/"法条判断分解.tsv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter="\t")
        w.writerow(["编号","问题","标注","应引用条文","最相关候选（仅诊断）","候选关联分（非概率）",
                    "强制三选一（仅诊断）","实际回答","实际引用","判断路径","原文"])
        w.writerows(trace)
    (dest/"ranking.json").write_text(json.dumps(dict(results),indent=2)+"\n")
    print(dict(results))

if __name__=="__main__":
    run(Path(sys.argv[1]))
