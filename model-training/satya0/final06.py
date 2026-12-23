"""New exam after the second lock. Replay the public CLI path individually, including spans."""
import json,sys
from pathlib import Path
from lock06b import check,read,check_locked,digest
from audit06b import recount,prior,run,data,suites,parse
from replay06 import capture,attach
from exam06 import FROZEN

STAMP="aa53f1f45ac59e6714c9c830c0396a95af63ba67600f62e2269986169e66832a"
def final(root):
    check_locked(root)
    d=root/"satya06b"
    check(digest(d/"locked.json")==STAMP,"Wrong reader")
    old=suites(root)
    from satya0 import freshlaw06
    import freshfacts06
    sets=dict(law=list(freshlaw06.cases(root)),facts=list(freshfacts06.cases(root)))
    check(freshlaw06.fingerprint(sets["law"])=="190741915a810aa3a4a94f0029867bee7a229e06e7525b4a2e772be7fe35c706","Law items changed")
    past=parse(root/"satya06/train.jsonl")+parse(root/"satya06/valid.jsonl")+parse(root/"satya04/regression.jsonl")
    past+=[r for rows in old.values() for r in rows]+[r for k,rows in prior(root) for r in rows]
    seen={(r["passage"],r["question"]) for r in past}
    section={s for r in past for s in r.get("sections",[])}
    for k,items in sets.items():
        check(len(items)=={"law":60,"facts":80}[k],"Size")
        for r in items:
            tag=(r["passage"],r["question"])
            check(tag not in seen and not section.intersection(r.get("sections",[])),"Overlapping test")
            seen.add(tag)
    return sets,old

def main(root):
    d=root/"satya06b"
    sets,old=final(root)
    f=d/"raw.json"
    if "--collect" in sys.argv:
        for k,t in sets.items():capture(root,t,"final-"+k)
        # capture() shares the immutable raw backbone directory with 0.6.
        files={k:digest(root/f"satya06/final-{k}-raw.jsonl") for k in sets}
        if not f.exists():f.write_text(json.dumps(files,indent=2))
    results={}
    for k,t in sets.items():
        path=root/f"satya06/final-{k}-raw.jsonl"
        check(digest(path)==read(f)[k],"Raw mismatch")
        results[k]=attach(parse(path),t)
    rows=recount(root,results.items(),"final")
    if "--live" not in sys.argv:return
    from classify06b import Reader
    reader=Reader(root)
    prev=[r for k,items in prior(root) for r in run(root,items)]
    earlier=[r for k,items in data(root,old,False) for r in run(root,items)]
    calls=[]
    for r in rows+earlier+prev:
        z=reader.predict(r["passage"],r["question"])
        check(z["choice"]==r["new"] and z["reason"]==r["reason"] and z["candidate_subjects"]==r["spans"]
              and z["citations"]==[dict(sentence=i,text=s) for i,s in zip(r["refs"],r["quotes"],strict=True)],
              "CLI mismatch "+r["id"])
        calls.append(dict(id=r["id"],passage=r["passage"],question=r["question"],**z))
    check(not reader.predict(" ","What?")["model_called"],"Blank passage")
    for p,q in [("Law."," "),("The secretary shall decide. "*420,"What?")]:
        try:reader.predict(p,q)
        except ValueError:pass
        else:raise ValueError("Expected input rejection")
    f=d/"live.jsonl"
    f.write_text("".join(json.dumps(t)+"\n" for t in calls))
    (d/"parity.json").write_text(json.dumps(dict(exam=len(rows),first=len(earlier),prior=len(prev),
                exact=len(calls),boundary=3,sha=digest(f)),indent=2))
    print("Live calls agree",len(calls),flush=True)

if __name__=="__main__":main(Path(sys.argv[1]))
