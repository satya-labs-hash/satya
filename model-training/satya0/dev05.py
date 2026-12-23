"""Development only. Never import 0.5 holdouts here."""
import json,sys
from pathlib import Path
from collections import Counter
from reader05 import prepare,choose,U
from train04 import parse
from exam04 import test_rows

def stored(root):
    d=root/"satya04"
    yield "archive",parse(d/"regression.jsonl")
    for name,gold in test_rows(root).items():
        raw=parse(d/("exam-"+name+".jsonl"))
        for data,r in zip(raw,gold,strict=True):
            assert data["question"]==r["question"] and data["passage"]==r["passage"]
            data.update(r)
        yield name,raw

def validate(root):
    d=root/"satya05"
    gold=parse(d/"valid.jsonl")
    raw=parse(d/"valid-raw.jsonl")
    for data,r in zip(raw,gold,strict=True):
        assert data["question"]==r["question"] and data["passage"]==r["passage"]
        data.update(r)
    return raw

def summary(rows,rep,level,force):
    cases=[]
    for r,c in zip(rows,rep,strict=True):
        p=choose(c,level,force)
        y=r["label"]
        cases.append({"y":y,**c["old"],**p})
    result=dict(n=len(rows),known=sum(t["y"]!=U for t in cases))
    for k in ("v3","v4","answer"):
        result[k]=dict(correct=sum(t[k]==t['y'] for t in cases),
           false=sum(t[k]!=U==t['y'] for t in cases),
           wrong=sum(t[k]!=U and t[k]!=t['y']!=U for t in cases))
    for k in ("v3","v4"):
        result[k].update(lost=sum(t[k]==t["y"]!=t["answer"] for t in cases),
               unsafe=sum(t[k]==U and t["answer"] not in (t["y"],U) for t in cases))
    return result,cases

def run(root):
    d=root/"satya05"
    data=validate(root)
    reps=prepare(root,data)
    rows=[]
    for lev in (.6,.7,.8,.85,.9,.95,.98):
        for certainty in (.65,.8,.9,.95):
            by={}
            for k in ("synthetic","law","prior"):
                ix=[j for j,r in enumerate(data) if r["category"].startswith(
                        dict(synthetic="conditional_",law="law_train",prior="prior_")[k])]
                val,_=summary([data[i] for i in ix],[reps[i] for i in ix],lev,certainty)
                by[k]=val
            utility=sum((s["answer"]["correct"]-3*(s["answer"]["false"]+s["answer"]["wrong"]))/s["n"]
                        for s in by.values())
            # Do not exchange an entire validation family's accuracy for
            # a lower score on unsupported answers in a different family.
            ok=all(s["answer"]["correct"]>=s["v4"]["correct"] and
                   s["answer"]["false"]<=s["v4"]["false"] and
                   s["answer"]["wrong"]<=s["v4"]["wrong"] for s in by.values())
            rows.append(dict(utility=utility,eligible=ok,level=lev,force=certainty,results=by))
    top=max((r for r in rows if r["eligible"]),key=lambda r:(r["utility"],r["level"],r["force"]))
    print("validation",top,flush=True)
    (d/"dev.json").write_text(json.dumps(dict(best=top,grid=rows),indent=2))
    for k,data in stored(root):
        if k.endswith("_reverse"):
            continue
        reps=prepare(root,data)
        stats,answers=summary(data,reps,top["level"],top["force"])
        print(k,stats,flush=True)
        bad=0
        log=[]
        for r,p,c in zip(data,answers,reps,strict=True):
            if p['answer']==r['label']:continue
            badprior=any(p[h]==r["label"] or (p[h]==U and p['answer']!=U) for h in ('v3','v4'))
            if badprior and bad<6:
                print(r["id"],p["y"],p["v3"],p["v4"],p["answer"],p["reason"],r["passage"][:115],r["question"][-75:])
                bad+=1
            log.append(dict(**p,id=r["id"],passage=r["passage"],question=r["question"],choices=c["choices"]))
        (d/("errors-"+k+".json")).write_text(json.dumps(log,indent=2))

if __name__=="__main__":
    run(Path(sys.argv[1]))
