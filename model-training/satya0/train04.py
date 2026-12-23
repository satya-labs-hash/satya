"""Fit two local neural heads on a frozen reader. No test data or test scores in selection."""
from pathlib import Path
import sys,json
import numpy as np
from cases01 import digest,LABELS
from check01 import read,check
from binding04 import inputs,local_scores,original
import evidence03

def parse(path):
    return list(map(json.loads,path.read_text().splitlines()))

def pack(rows):
    xy=[]
    which=[]
    target=[]
    for j,r in enumerate(rows):
        if r["route"]!="binding":
            continue
        xy.extend(inputs(r["question"],r["clauses"]))
        for c in r["clauses"]:
            which.append(j)
            if "local" in r:
                target.append(LABELS.index(r["local"][c["sentence"]-1]))
            else:
                target.append(-1)
    return [np.array(u,dtype=np.float64) for u in zip(*xy)],np.array(target),np.array(which)

def make(shape,n,rng):
    x=[rng.normal(0,.13,(shape,48)),np.zeros(48),rng.normal(0,.13,(48,n)),np.zeros(n)]
    return x,[np.zeros_like(w) for w in x],[np.zeros_like(w) for w in x]

def update(head,x,y,step,lr):
    weights,m,v=head
    a,b,c,d=weights
    h=np.tanh(x@a+b)
    s=h@c+d
    if s.shape[1]==1:
        probs=1/(1+np.exp(-s))
        error=probs-y
        loss=np.logaddexp(0,s)-s*y
    else:
        z=s-s.max(axis=1,keepdims=True)
        probs=np.exp(z)/np.exp(z).sum(1,keepdims=True)
        error=probs-y
        loss=-(np.log(probs+1e-20)*y).sum(1)
    error/=len(y)
    dh=(error@c.T)*(1-h*h)
    for j,g in enumerate((x.T@dh,dh.sum(0),h.T@error,error.sum(0))):
        m[j]=.9*m[j]+.1*g
        v[j]=.99*v[j]+.01*g*g
        weights[j]-=lr*((m[j]/(1-.9**step))/(np.sqrt(v[j]/(1-.99**step))+1e-8)+.0004*weights[j])
    return float(loss.mean())

def assess(rows,y,which,scores,threshold):
    pred=np.array([LABELS.index(r["previous"]) for r in rows])
    gold=np.array([LABELS.index(r["label"]) for r in rows])
    active=scores[:,0]>=threshold
    strong=np.bincount(which[active],minlength=len(rows))>0
    active|=strong[which] & (scores[:,0]>=min(threshold,.35))
    weak=scores[:,0]>=min(.15,threshold)
    unique=np.bincount(which[weak],minlength=len(rows))==1
    agreement=scores[np.arange(len(which)),1+np.minimum(2,pred[which])]>=.95
    active|=weak & unique[which] & (pred[which]!=3) & agreement
    k=which[active]
    stat=scores[active,1:]
    force=np.where(stat.max(1)>=.60,stat.argmax(1),3)
    counts=np.zeros((len(rows),4),dtype=int)
    np.add.at(counts,(k,force),1)
    predicted=(counts>0).argmax(1)
    pred[which]=np.where((counts>0).sum(1)==1,predicted,3)[which]
    wrong_source=np.zeros(len(rows),dtype=bool)
    np.logical_or.at(wrong_source,which,active!=(y<3))
    return dict(n=len(rows),correct=int((gold==pred).sum()),
                grounded=int(((gold==pred)&~wrong_source).sum()) if min(y)>=0 else None,
                known=int((gold<3).sum()),supported=int(((pred==gold)&(gold<3)).sum()),
                overreach=int(((gold==3)&(pred<3)).sum()),wrong=int(((gold<3)&(pred<3)&(gold!=pred)).sum()))

def run(root):
    dest=root/"satya04"
    meta=read(dest/"features.json")
    check(meta["router"]==digest(Path(__file__).with_name("route04.py")),"Route changed")
    check(meta["base"]==digest(root/"satya03c/model.safetensors"),"Base changed")
    check(meta["source"]==digest(dest/"data/manifest.json"),"Data changed")
    for split in ("train","valid"):
        check(meta[split]==digest(dest/(split+"-encoded.jsonl")),"Encoding changed")
    rng=np.random.default_rng(44104)
    training=parse(dest/"train-encoded.jsonl")+parse(dest/"rehearsal.jsonl")+parse(dest/"gap-train.jsonl")
    train={(r["passage"],r["question"]) for r in training}
    xs,y,_=pack(training)
    positive=y<3
    ys=positive.astype(float)[:,None]
    ym=np.eye(3)[y[positive]]
    xm=xs[1][positive]
    print("training rows",len(y),"relevant",len(ym),flush=True)
    hold=parse(dest/"valid-encoded.jsonl")+parse(dest/"gap-valid.jsonl")
    for r,v in zip(hold,original(hold,evidence03.load(root/"satya03c")),strict=True):
        r["previous"]=v
    anchors=parse(dest/"anchors.jsonl")
    gaps=[r for r in hold if r["category"]=="law_coverage"]
    max_gap=sum(r["previous"]!="unknown" and r["label"]=="unknown" for r in gaps)
    min_gap=sum(r["previous"]==r["label"]!="unknown" for r in gaps)
    check(not train.intersection((r["passage"],r["question"]) for r in hold+anchors),"Validation contamination")
    prior=sum(r["label"]==r["previous"] for r in anchors)
    unsafe=sum(r["label"]=="unknown" and r["previous"]!="unknown" for r in anchors)
    print("old validation",prior,unsafe,flush=True)
    checks=[(r,*pack(r)) for r in (hold,anchors,gaps)]
    nets=[make(xs[0].shape[1],1,rng),make(xm.shape[1],3,rng)]
    curve=[]
    best=None
    debug=None
    steps=[0,0]
    for epoch in range(1,19):
        loss=[]
        for k,(x,labels) in enumerate(((xs[0],ys),(xm,ym))):
            order=rng.permutation(len(x))
            losses=[]
            for idx in range(0,len(x),192):
                ii=order[idx:idx+192]
                steps[k]+=1
                losses.append(update(nets[k],x[ii],labels[ii],steps[k],.004 if epoch<12 else .0015))
            loss.append(np.mean(losses).item())
        params=[net[0] for net in nets]
        check(all(np.isfinite(v).all() for net in params for v in net),"Training diverged")
        results=[(r,truth,n,local_scores(x,params)) for r,x,truth,n in checks]
        for level in (.35,.45,.50,.55,.65,.75,.85,.90,.95):
            val,old,gap=[assess(*v,level) for v in results]
            eligible=(old["correct"]>=prior and old["overreach"]<=unsafe and
                      gap["overreach"]<=max_gap and gap["supported"]>=min_gap)
            utility=val["grounded"]-3*(val["overreach"]+val["wrong"])
            row=dict(epoch=epoch,threshold=level,validation=val,old=old,gap=gap,eligible=eligible,
                     losses=loss,utility=utility)
            curve.append(row)
            if debug is None or utility>debug[0]:
                debug=(utility,level,[[a.copy() for a in group] for group in params])
            key=(utility,old["correct"],-old["overreach"],level,-epoch)
            if eligible and (best is None or key>best[0]):
                best=(key,row,[[a.copy() for a in group] for group in params])
        print(epoch,[round(v,4) for v in loss],(best[0] if best else None),flush=True)
    (dest/"selection.json").write_text(json.dumps(dict(previous_correct=prior,previous_overreach=unsafe,
        min_gap=min_gap,max_gap=max_gap,grid=curve),indent=2))
    if best is None:
        from binding04 import decision_rows
        dev=decision_rows(anchors,debug[2],debug[1],[r["previous"] for r in anchors])
        (dest/"rejected.json").write_text(json.dumps([dict(**d,label=r["label"],previous=r["previous"],
            passage=r["passage"],question=r["question"]) for r,d in zip(anchors,dev) if
            r["label"]==r["previous"] and d["prediction"]!=r["previous"]],indent=2))
        raise ValueError("No safe head")
    name=dest/"binding.npz"
    np.savez(name,**{k+str(j):w for k,g in zip(("scope","force"),best[2]) for j,w in enumerate(g)})
    files=["satya03c/"+s for s in ("model.safetensors","data/tokenizer.json","config.json","calibration.json")]
    files+=["satya04/binding.npz"]
    src=["route04.py","binding04.py","extract04.py","evidence03.py","scope03.py","replay04.py","gaps04.py",
         "model.py","train04.py","corpus04.py","context02.py","verify03.py"]
    settings=dict(**best[1],trainable=sum(w.size for g in best[2] for w in g),steps=steps,
        files={f:digest(root/f) for f in files},code={f:digest(Path(__file__).with_name(f)) for f in src},
        anchor_hash=digest(dest/"anchors.jsonl"),rehearsal=digest(dest/"rehearsal.jsonl"),inputs=meta,
        gap_hashes={s:digest(dest/("gap-"+s+".jsonl")) for s in ("train","valid")})
    (dest/"selected.json").write_text(json.dumps(settings,indent=2)+"\n")
    print("selected",best[1],"trained params",settings["trainable"])

if __name__=="__main__":
    run(Path(sys.argv[1]))
