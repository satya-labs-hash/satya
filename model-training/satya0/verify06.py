"""Score the reserved long-subject set once, then independently feed each case to the local CLI."""
import sys,json,csv
from pathlib import Path
from lock06c import check,check_locked,read,digest
from audit06c import tables,compare,audit,parse,attach,prior
from replay06 import capture
from final06 import final

def exam(root):
    check_locked(root)
    d=root/"satya06c"
    check(digest(d/"locked.json")=="1b52c539549ac0ef684a90ce5aeae72c2d0ab32e8ecee00b15242ed70ca81294","Lock mismatch")
    second,first=final(root)
    from satya0 import relative06
    items=list(relative06.cases(root))
    check(relative06.fingerprint(items)=="6bcf296cd62dae9b8248807ba396b758a981d9d0db48352cb14df09d254f0a65","Wrong exam")
    past=parse(root/"satya06/train.jsonl")+parse(root/"satya06/valid.jsonl")+parse(root/"satya04/regression.jsonl")
    past+=[r for k,rows in prior(root) for r in rows]
    past+=[r for sets in (first,second) for rows in sets.values() for r in rows]
    sec={s for r in past for s in r.get("sections",[])}
    texts={r["passage"] for r in past+parse(d/"modifiers.jsonl")}
    check(len(items)==42 and len({r["id"] for r in items})==21 and len({(r["passage"],r["question"]) for r in items})==42,"Bad pairs")
    for r in items:
        check(not sec.intersection(r["sections"]) and r["passage"] not in texts,"Holdout contamination")
    return items

def main(root):
    d=root/"satya06c";test=exam(root)
    scores=root/"satya06/relative-raw.jsonl";stamp=d/"raw.json"
    if "--collect" in sys.argv:
        capture(root,test,"relative")
        if not stamp.exists():stamp.write_text(json.dumps(dict(sha=digest(scores)),indent=2))
    check(read(stamp)["sha"]==digest(scores),"GPU scores differ")
    batch=audit(root,"final",[("relative",attach(parse(scores),test))])
    if "--live" not in sys.argv:return
    from classify06c import Reader
    from extract04 import extract
    reader=Reader(root)
    groups=[("independent",attach(parse(scores),test))]
    for name,sets in tables(root):
        if name=="old":break
        for k,items in sets:
            groups.append((name+"-"+k,items))
            batch+=compare(root,items)
    # Match deployed input shape even in offline evaluation. Keep all batch scores for comparison.
    single=[]
    for name,items in groups:
        raw=[]
        for r in items:
            sample=dict(passage=r["passage"].strip(),question=r["question"].strip())
            extract(reader.net,reader.tokenizer,[sample])
            raw.append(dict({k:v for k,v in r.items() if k not in ("previous","raw","clauses","route")},**sample))
        single.append((name,raw))
    rows=audit(root,"individual",single)
    drift=[]
    for t,r in zip(batch,rows,strict=True):
        check((t["passage"],t["question"])==(r["passage"],r["question"]),"Input mismatch")
        changed={k:[t[k],r[k]] for k in ("v3","v4","v5","b","six","mid","new","refs","reason","spans") if t[k]!=r[k]}
        if changed:drift.append(dict(id=t["id"],question=t["question"],label=t["label"],changes=changed))
    (d/"batch-differences.json").write_text(json.dumps(drift,indent=2))
    print("Batch vs single:",len(drift),"changed rows, including",sum("new" in r["changes"] for r in drift),"answer changes",flush=True)
    (d/"single-raw.jsonl").write_text("".join(json.dumps({k:t[k] for k in ("passage","question","raw","clauses","route")})+"\n" for _,items in single for t in items))
    outputs=[]
    for r in rows:
        y=reader.predict(r["passage"],r["question"])
        check(y["choice"]==r["new"] and y["reason"]==r["reason"] and y["candidate_subjects"]==r["spans"]
           and y["citations"]==[dict(sentence=i,text=s) for i,s in zip(r["refs"],r["quotes"],strict=True)],"Live mismatch "+r["id"])
        outputs.append(dict(id=r["id"],passage=r["passage"],question=r["question"],**y))
    check(not reader.predict(" ","What?")["model_called"],"Blank passage")
    for p,q in [("Law."," "),("The secretary shall decide. "*420,"What?")]:
        try:reader.predict(p,q)
        except ValueError:pass
        else:raise ValueError("Expected input rejection")
    f=d/"live.jsonl";check(len(outputs)==627,"Live test size")
    f.write_text("".join(json.dumps(t)+"\n" for t in outputs))
    (d/"parity.json").write_text(json.dumps(dict(final=len(test),exact=len(outputs),boundary=3,sha=digest(f),
         batch_differences=len(drift),batch_answers_changed=sum("new" in r["changes"] for r in drift)),indent=2))
    print("Live calls agree",len(outputs),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]))
