"""Experimental interpretation of one supplied English passage. No external search."""
from pathlib import Path
import argparse
import json
import mlx.core as mx

from cases01 import LABELS,digest
from check01 import read,check
from scope03 import load,vectors,predict,decode
import evidence03 as evidence


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("run",type=Path)
    p.add_argument("--passage",required=True)
    p.add_argument("--question",required=True)
    p.add_argument("--network-only",action="store_true",help="Bypass the trained evidence readout for diagnostics")
    a=p.parse_args()
    if not a.question.strip():
        p.error("An English question is required")
    if not a.passage.strip():
        print(json.dumps(dict(choice="unknown",source="empty_input_guard",model_called=False)))
        return
    passage=a.passage.strip()
    if not passage.endswith((".", "!", "?",'."', ".”")):
        passage+="."
    prompt=passage+" "+a.question.strip()
    mx.set_cache_limit(128*1024*1024)
    state=read(a.run/"progress.json")
    check(state["weights"]==digest(a.run/"model.safetensors"),"Checkpoint changed")
    net,t=load(a.run)
    try:
        x,pos=vectors([prompt],t)
    except ValueError as e:
        p.error(str(e))
    logits=predict(net,(x,pos),t)
    threshold=state["threshold"]
    readout="network_only"
    if not a.network_only and (a.run/"calibration.json").exists():
        cfg=evidence.load(a.run)
        data=[evidence.describe(prompt)]
        logits=evidence.apply(data,logits,cfg)
        threshold=float(evidence.thresholds(data,cfg)[0])
        readout="network_and_evidence" if threshold==cfg["threshold"] else "context_only"
    y,score=decode(logits,threshold)
    print(json.dumps(dict(choice=LABELS[y[0]],source="model",model_called=True,
                          score=score[0],threshold=threshold,score_is_calibrated=False,readout=readout,
                          scope="supplied passage only",checkpoint=state["weights"]),indent=2))


if __name__=="__main__":
    main()
