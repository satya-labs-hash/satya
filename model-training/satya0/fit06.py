"""Train only the two new small networks. Section-level validation, fixed seed and epochs."""
import json,sys,random
from pathlib import Path
import numpy as np
from train04 import make,update
from trainlaw06 import cases
from roles06 import scan,locate,comparison,inspect,digest,keys,split_question,check

def simulated():
    rng=random.Random(6821)
    actors=["the Secretary of Trade","an accountant","the accounts officer","the civil service board",
            "the court examiner","the registrar","the assessor","the inspection office","the state director",
            "a regional auditor","the agent","the records office","the clerk","the payee","a council member",
            "the branch manager","the Board of Appeal","the ethics panel","the bureau","the senior delegate"]
    for i in range(640):
        a,b,c,d=rng.sample(actors,4)
        v,part,ing,obj=rng.choice([("furnish","furnished","furnishing","a ledger"),
              ("send","sent","sending","the roster"),("submit","submitted","submitting","a report"),
              ("issue","issued","issuing","a writ"),("forward","forwarded","forwarding","the petition"),
              ("transfer","transferred","transferring","the account")])
        modal=rng.choice(["may","shall","must","may not","shall not","must not"])
        forms=[f"{a} {modal} {v} {obj} to {b}.",f"{obj} {modal} be {part} by {a} to {b}.",
               f"After consulting {c}, {a} {modal} {v} {obj} to {b}.",
               f"{a}, with the approval of {c}, {modal} {v} {obj} to {b}.",
               f"{a} {modal} {v} {obj} to {b} after notifying {c}.",
               f"On application by {c}, {obj} {modal} be {part} by {a} to {b}.",
               f"{a} {modal} {v} {obj} to {b} on behalf of {c}.",
               f"{a}, in consultation with {c}, {modal} {v} {obj} to {b}."]
        s=forms[i%len(forms)]
        s=s[0].upper()+s[1:]
        j=s.lower().index(a.lower())
        other=rng.choice([b,c,d,f"an officer of {a}",f"{b} who is not {a}",f"an associate acting for {a}"])
        for role,who,target in [("supported",a,b),("actor",other,b),("recipient",a,rng.choice([d,c,a]))]:
            q=rng.choice(["How is {} treated?", "What follows about {}?", "What does the law say about {}?", "How does this provision classify {}?"]).format(f"{who} {ing} {obj} to {target}")
            if role!="recipient" or i%5==0:
                yield dict(id="generated-"+str(i),passage=s,question=q,role=role,holder=s[j:j+len(a)],sections=[])

def fit(x,y,rng,epochs):
    x=np.array(x,float);y=np.array(y,float)[:,None]
    net=make(x.shape[1],1,rng)
    step=0
    for ep in range(epochs):
        idx=rng.permutation(len(y))
        for j in range(0,len(idx),96):
            batch=idx[j:j+96]
            step+=1
            update(net,x[batch],y[batch],step,.003 if ep<epochs*.8 else .0009)
    return net[0]

def train(rows):
    rng=np.random.default_rng(67121)
    unique={r["passage"]:r["holder"] for r in rows}
    data=[];y=[]
    for s,h in unique.items():
        spans,x=scan(s)
        if not spans: continue
        a=s.index(h);b=a+len(h)
        data.extend(x)
        y.extend(a<=i and j<=b for i,j in spans)
    span=fit(data,y,rng,22)
    pool={s:locate(s,span) for s in unique}
    x=[];y=[]
    for r in rows+[r for r in rows if r["sections"]]*3:
        s=r["passage"]
        q=split_question(r["question"])[0]
        x.append(comparison(s,q,pool[s])[0])
        y.append(r["role"]=="supported")
    scope=fit(x,y,rng,14)
    return dict(span=span,scope=scope)

def dev(model,rows):
    out={}
    for r in rows:
        s=r["passage"];q=split_question(r["question"])[0]
        z=inspect(s,q,model)
        out[s]=(z["holder"],r["holder"])
    d=dict(spans=len(out),exact=sum(a==b for a,b in out.values()),normalized=sum(keys(a)==keys(b) for a,b in out.values()))
    for k in ("actor","recipient","supported"):
        group=[r for r in rows if r["role"]==k]
        pred=[inspect(r["passage"],split_question(r["question"])[0],model)["support"]>=.5 for r in group]
        d[k]=dict(n=len(group),correct=sum(t==(k=="supported") for t in pred))
    return d

def datasets(root):
    raw=cases(root)
    ids=sorted({r["id"] for r in raw})
    devs=set(random.Random(6673).sample(ids,17))
    law=[r for r in raw if r["id"] not in devs]
    valid=[r for r in raw if r["id"] in devs]
    return law,list(simulated()),valid

def main(root,repeat=False):
    dest=root/"satya06"; dest.mkdir(exist_ok=True)
    law,sim,valid=datasets(root)
    rows=law+sim
    model=train(rows)
    arrays={k+str(i):w for k,ww in model.items() for i,w in enumerate(ww)}
    path=dest/"roles.npz"
    if repeat:
        with np.load(path,allow_pickle=False) as saved:
            check(all(np.array_equal(w,saved[k]) for k,w in arrays.items()),"Weight drift")
        print("Reproduced all weights exactly.")
        return
    manifest={}
    for k,d in [("train",rows),("valid",valid)]:
        f=dest/(k+".jsonl")
        f.write_text("".join(json.dumps(t,sort_keys=True)+"\n" for t in d))
        manifest[k]=digest(f)
    np.savez(path,**arrays)
    report=dict(questions=dict(train_law=len(law),train_generated=len(sim),valid_law=len(valid)),
        sections=dict(train=len({r["id"] for r in law}),valid=len({r["id"] for r in valid})),
        parameters={k:sum(w.size for w in v) for k,v in model.items()},weights=digest(path),data=manifest,
        files={f:digest(Path(__file__).with_name(f)) for f in ("trainlaw06.py","roles06.py","fit06.py","train04.py")},
        dev=dev(model,valid))
    (dest/"training.json").write_text(json.dumps(report,indent=2))
    print(report["questions"],report["sections"],report["parameters"],report["dev"])
if __name__=="__main__":
    main(Path(sys.argv[1]),"--repeat" in sys.argv)
