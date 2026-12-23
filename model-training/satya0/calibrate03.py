"""Fit a small readout without opening any test file. Leave related questions in one fold."""
from pathlib import Path
from collections import Counter
import sys,json
import hashlib
import numpy as np
import evidence03 as ev
from check01 import check,read
from verify03 import decision
from cases01 import LABELS,digest,read_data


def lr(x,y,penalty):
    w=np.zeros(x.shape[1])
    reg=penalty*np.eye(len(w))
    for _ in range(25):
        p=ev.sigmoid(x@w)
        h=x.T@((p*(1-p))[:,None]*x)+reg
        delta=np.linalg.solve(h,x.T@(p-y)+reg@w)
        w-=delta
        if np.linalg.norm(delta)<1e-7:
            break
    return w


def fit(root,run):
    tr=read_data(run/"data","train")
    pool=[(q,y) for r in tr for q,y in zip(r["prompt"],r["label"]) if y!="unknown"]
    desc=[ev.describe(q) for q,y in pool]
    vocab=sorted({name for _,signals in desc for name in signals})
    features=ev.form_matrix(desc,vocab)
    status=np.column_stack([lr(features,np.array([int(y==label) for _,y in pool]),6)
                            for label in LABELS[:3]])
    state=read(run/"progress.json")
    valid=read_data(run/"data","valid")
    batch=[(r,q,y) for r in valid for q,y in zip(r["prompt"],r["label"])]
    logits=np.array(read(run/("validation-%s.json"%state["best_epoch"]))["logits"])
    desc=[ev.describe(q) for r,q,y in batch]
    y=np.array([LABELS.index(label) for _,_,label in batch])
    legal=np.array(["section" in r for r,_,_ in batch])
    # Rephrasings from the same section, and both sides of a pair, never cross folds.
    fold=np.array([int(hashlib.sha256(str(r.get("section",r["id"])).encode()).hexdigest(),16)%5
                   for r,_,_ in batch])
    more=read(run/"near.json")
    check(more["model"]==state["weights"] and more["code"]==digest(Path(__file__).with_name("near03.py")),"Invalid controls")
    controls=more["examples"]
    truth=np.array([r["label"]!=3 for r in controls],dtype=float)
    # Additional fit with the neural scores masked. Learn to use the supplied text
    # when the network has low confidence in a paraphrase. These are not predictions.
    extra=[(q,t) for r in tr for q,t in zip(r["prompt"],r["label"])]
    extra.extend((r["prompt"],LABELS[r["label"]]) for r in controls)
    masked=[ev.describe(q) for q,t in extra]
    context=ev.design(masked,np.zeros((len(extra),4)))
    targets=np.array([t!="unknown" for q,t in extra],dtype=float)
    text=lr(context,targets,4).tolist()
    local=lr(ev.lexical(masked),targets,4).tolist()
    x=ev.combine(desc,logits,text)
    matrix=ev.combine([ev.describe(r["prompt"]) for r in controls],np.array([r["raw"] for r in controls]),text)
    def solve(mask):
        return lr(np.vstack((x[mask],matrix)),np.r_[(y[mask]!=3)*1.,truth],2.)
    cfg=dict(vocab=vocab,status=status.tolist(),weight=1.,text=text,local=local,model=digest(run/"model.safetensors"),
             context_threshold=state["threshold"],
             features=digest(Path(ev.__file__)),source=digest(Path(__file__)),
             extra=digest(run/"near.json"),validation=digest(run/"data/valid.jsonl"),
             basis=solve(np.ones(len(y),dtype=bool)).tolist())
    crossfit=ev.apply(desc,logits,cfg)
    for j in range(5):
        train=fold!=j
        fold_config=dict(cfg,basis=solve(train).tolist())
        crossfit[~train]=ev.apply([d for d,b in zip(desc,train) if not b],logits[~train],fold_config)
    curve=[]
    for t in np.arange(.25,.951,.025):
        t=round(float(t),3)
        levels=ev.thresholds(desc,dict(cfg,threshold=t))
        pred=np.array([LABELS.index(decision(v.tolist(),z)[0]) for v,z in zip(crossfit,levels)])
        cover=float((pred[y<3]!=3).mean())
        legal_cover=float((pred[(y<3)&legal]!=3).mean())
        good=int(((pred==y)&(y!=3)).sum())
        wrong=int(((pred!=y)&(pred!=3)).sum())
        curve.append(dict(threshold=t,coverage=cover,statute_coverage=legal_cover,
                          correct_known=good,errors=wrong,utility=good-3*wrong))
    valid=[r for r in curve if min(r["coverage"],r["statute_coverage"])>=.75]
    check(valid,"Coverage floor not reached")
    best=max(valid,key=lambda r:(r["utility"],-r["errors"],r["threshold"]))
    cfg.update(threshold=best["threshold"],validation_grid=curve,selection=best)
    (run/"calibration.json").write_text(json.dumps(cfg,indent=2)+"\n")
    print("5-fold readout selection",best)


def evaluate(run):
    cfg=ev.load(run)
    groups=run/"dev/second"
    for name in sorted(groups.glob("*.json")):
        rows=read(name)
        desc=[ev.describe(r["question"]) for r in rows]
        scores=ev.apply(desc,[r["raw"] for r in rows],cfg)
        preds=[decision(v.tolist(),z)[0] for v,z in zip(scores,ev.thresholds(desc,cfg))]
        y=[r["label"] for r in rows]
        n=sum(t!="unknown" for t in y)
        good=sum(t==u!="unknown" for t,u in zip(y,preds))
        refused=sum(t!="unknown" and u=="unknown" for t,u in zip(y,preds))
        over=sum(t=="unknown" and u!="unknown" for t,u in zip(y,preds))
        print(name.stem,"known",good,"/",n,"wrong",n-refused-good,"over",over,"/",len(y)-n)


if __name__=="__main__":
    root=Path(sys.argv[1])
    run=root/"satya03c"
    fit(root,run)
    if "--dev" in sys.argv:
        evaluate(run)
