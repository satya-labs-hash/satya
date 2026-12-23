"""Fit local text models for clause meaning, support and status of the prerequisite.
Weights are entirely new. Nothing in the deployed 0.3c or experimental 0.4 is updated.
"""
from pathlib import Path
from collections import Counter
import sys,json
import numpy as np
from corpus05 import force_samples, U
from cases01 import digest,LABELS
from train04 import make,update,parse
from binding04 import forward
from language05 import context,force_features,align_features,fact_features

def design(rows,split):
    force=[(force_features(t),LABELS.index(y)) for t,y in force_samples(split)]
    scope,relation=[],[]
    for r in rows:
        q,s,rules,facts=context(r["passage"],r["question"])
        for t in rules:
            correct=t["index"]==r.get("target",1)
            feat=align_features(t["main"],q,[j["main"] for j in rules if j!=t],[v for _,v in facts])
            family=r["category"]
            # In conditional synthetic material an applicable actor and act can
            # still lack a prerequisite. The two targets are kept separate.
            support=correct and r.get("aligned", r["label"]!=U or family in
                          ("law_train_missing_fact","law_train_unmet_or_unclear"))
            weight=1 if "main" in r else 4 if family=="prior_provision" else 8
            scope.extend([(feat,int(support))]*weight)
            if not correct:
                continue
            y=r.get("force",r["label"])
            if y!=U or family=="law_train_limited_effect":
                force.extend([(force_features(t["main"]),LABELS.index(y))]*(1 if "main" in r else 3))
            if t["mode"]!="none" and "relation" in r:
                for _,fact in facts or [(0,"")]:
                    relation.append((fact_features(t["cond"],fact),r["relation"]))
            # Add explicit premise annotations from manually written facts.
            # "Unless" needs an inapplicable exception. A missing fact proves
            # neither branch. Do not convert other negative answers into facts.
            elif family.startswith("law_train_") and t["mode"]!="none":
                if family=="law_train_conditional" and facts and r["label"]!=U and t["mode"]!="only":
                    relation.extend([(fact_features(t["cond"],facts[0][1]),int(t["mode"]=="unless"))]*12)
                elif family in ("law_train_missing_fact","law_train_unmet_or_unclear"):
                    relation.extend([(fact_features(t["cond"],facts[0][1] if facts else ""),2)]*6)
    return dict(force=force,scope=scope,relation=relation)

def xy(pairs):
    x,y=zip(*pairs)
    return np.array(x,dtype=float),np.asarray(y)

def train(root):
    folder=root/"satya05"
    meta=json.loads((folder/"corpus.json").read_text())
    train,valid=[design(parse(folder/(s+".jsonl")),s) for s in ("train","valid")]
    report={}
    weights={}
    for k,num in [('force',4),('scope',2),('relation',3)]:
        # Keep every shuffle stream independent of other heads' data volume.
        seed={"force":537,"scope":538,"relation":539}[k]
        rng=np.random.default_rng(seed)
        x,y=xy(train[k])
        xv,yv=xy(valid[k])
        targets=np.eye(num)[y]
        net=make(x.shape[1],num,rng)
        history=[]
        best=None
        step=0
        for epoch in range(1,25):
            order=rng.permutation(len(x))
            for j in range(0,len(x),128):
                ix=order[j:j+128]
                step+=1
                update(net,x[ix],targets[ix],step,.004 if epoch<=16 else .001)
            logits=forward(xv,net[0])
            logits-=logits.max(axis=1,keepdims=True)
            loss=float((np.log(np.exp(logits).sum(axis=1))-logits[np.arange(len(xv)),yv]).mean())
            assert np.isfinite(loss)
            accurate=int((logits.argmax(1)==yv).sum())
            history.append(dict(epoch=epoch,valid_loss=loss,correct=accurate))
            if best is None or best[0]>loss:
                best=loss,history[-1],[m.copy() for m in net[0]]
        weights.update({k+str(i):a for i,a in enumerate(best[2])})
        print(k,len(x),len(xv),best[1],flush=True)
        report[k]=dict(seed=seed,selected=best[1],train=len(x),valid=len(xv),labels=np.bincount(y).tolist(),history=history)
    np.savez(folder/"language.npz",**weights)
    for s in ("train","valid"):
        assert meta[s]["file"]==digest(folder/(s+".jsonl"))
    result=dict(parameters=sum(w.size for w in weights.values()),runs=report,training=meta,
              sha=digest(folder/"language.npz"),sources={name:digest(Path(__file__).with_name(name))
              for name in ["train05.py","language05.py","corpus05.py","trainlaw05.py","train04.py"]})
    (folder/"training.json").write_text(json.dumps(result,indent=2)+"\n")

if __name__=="__main__":
    train(Path(sys.argv[1]))
