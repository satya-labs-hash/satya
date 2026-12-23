"""Blind scoring after the lock. Verify caller grouping, duplicates, order and full responses."""
from pathlib import Path
import sys,json,random
from collections import Counter
from lock07 import check_locked,digest,check,read
from audit07 import history,evaluate,record,export,parse,summary
from classify07 import Reader
from corpus05 import U

LOCK="bc229e596a20c37d2e3f3cf8a7d6941020359d49e939f4b803057aa345dc49e5"
def exams(root):
    check_locked(root);d=root/"satya07"
    check(digest(d/"locked.json")==LOCK,"Wrong lock")
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    from satya0 import holdlaw07
    import holdfacts07
    bank=dict(law=list(holdlaw07.cases(root)),facts=list(holdfacts07.cases(root)))
    check(holdlaw07.fingerprint(bank["law"])=="45ee9c5df898554611b01528742c729e684a3f9216cf56efc80a87e8a04a32f3","Law drift")
    check(holdfacts07.fingerprint(bank["facts"])=="8e7322307a0510178a18ad2ac1c5da7fbefba4b726766dae47f3bbfa51f04bef","Fact drift")
    past,origin=history(root)
    seen={(r["passage"],r["question"]) for r in past+parse(root/"satya04/regression.jsonl")}
    sections={k for r in origin+parse(root/"satya06/train.jsonl")+parse(root/"satya06/valid.jsonl") for k in r.get("sections",[]) if k}
    train_text={r["passage"] for r in parse(root/"satya06/train.jsonl")+parse(root/"satya06c/modifiers.jsonl")}
    for k,items in bank.items():
        group=Counter(r["id"] for r in items)
        check(len(group)==dict(law=33,facts=30)[k] and set(group.values())=={dict(law=3,facts=4)[k]},"Broken groups")
        for r in items:
            pair=r["passage"],r["question"]
            check(pair not in seen and not sections.intersection(r.get("sections",[])) and r["passage"] not in train_text,"Leakage")
            seen.add(pair)
            check((r["kind"] in ("direct","equivalent"))==(r["label"]!=U),"Inconsistent relation")
    return bank

def full(root,reader,bank,collect=False):
    d=root/"satya07"
    allrows=[];test={};result={};manifest={}
    for k,items in bank.items():
        f=d/(k+"-raw.jsonl")
        if collect:
            from stable07 import extract
            raw=extract(reader.net,reader.tok,[dict(passage=t["passage"],question=t["question"]) for t in items])
            text="".join(json.dumps(r)+"\n" for r in raw)
            if f.exists():check(f.read_text()==text,"GPU drift "+k)
            else:f.write_text(text)
        manifest[k]=digest(f)
        raw=parse(f)
        rows=evaluate(reader.config,raw,items)
        test[k]=rows
        result[k]=record(d,"blind-"+k,rows)
        print(result[k]["before"],result[k]["answer"],flush=True)
        allrows+=rows
    if collect and not (d/"raw.json").exists():(d/"raw.json").write_text(json.dumps(manifest,indent=2))
    check(manifest==read(d/"raw.json"),"Input drift")
    export(d/"blind-errors.tsv",[r for r in allrows if r["answer"]!=r["label"]])
    export(d/"blind-losses.tsv",[r for r in allrows if r["before"]==r["label"]!=r["answer"]])
    (d/"blind.json").write_text(json.dumps(result,indent=2))
    return allrows

def live(root,reader,exam):
    d=root/"satya07"
    rows=exam+evaluate(reader.config,*history(root))
    payload=[dict(passage=r["passage"],question=r["question"]) for r in rows]
    single=[]
    for r in rows:
        out=reader.predict(r["passage"],r["question"])
        check(out["choice"]==r["answer"] and out["reason"]==r["why"] and out["candidate_subjects"]==r["spans"]
              and (out["assessment"] or {})==r["assessment"] and out["citations"]==[dict(sentence=i,text=s)
                 for i,s in zip(r["refs"],r["quotes"],strict=True)],"Single request mismatch "+r["id"])
        single.append(out)
    ids=list(range(len(rows)));rng=random.Random(200741)
    tests=[]
    for width,order in [(2,ids),(7,ids[::-1]),(32,rng.sample(ids,len(ids))),(128,ids[1::2]+ids[::2]),(len(ids)+12,ids+ids[:12])]:
        count=0
        for j in range(0,len(order),width):
            indices=order[j:j+width]
            cases=[{**payload[i],"label":"unused","id":"unused"} for i in indices]
            batch=reader.predict_many(cases)
            check(len(batch)==len(indices),"Input lost")
            for i,y in zip(indices,batch,strict=True):
                check(y==single[i],"Batch response drift "+rows[i]["id"])
                count+=1
        tests.append(dict(width=width,calls=count,mismatch=0))
        print("Verified",width,count,flush=True)
    check(reader.predict_many([])==[],"Empty batch")
    mix=reader.predict_many([payload[0],dict(passage="",question="What?"),payload[0]])
    check(not mix[1]["model_called"] and mix[0]==mix[2]==single[0],"Empty input alignment")
    for p,q in [("Law."," "),("The secretary shall decide. "*420,"What?")]:
        try:reader.predict(p,q)
        except ValueError:pass
        else:raise ValueError("Expected input rejection")
    path=d/"live.jsonl"
    path.write_text("".join(json.dumps(dict(id=r["id"],text=x,result=y))+"\n" for r,x,y in zip(rows,payload,single,strict=True)))
    info=dict(single=len(rows),exam=len(exam),mismatches=0,tests=tests,checks=sum(t["calls"] for t in tests),
              boundary=4,sha=digest(path))
    (d/"parity.json").write_text(json.dumps(info,indent=2))
    print(info)
def main(root):
    from reader07 import state
    from types import SimpleNamespace
    bank=exams(root)
    reader=Reader(root) if set(sys.argv)&{"--collect","--live"} else SimpleNamespace(config=state(root))
    rows=full(root,reader,bank,"--collect" in sys.argv)
    if "--live" in sys.argv:live(root,reader,rows)
if __name__=="__main__":main(Path(sys.argv[1]))
