"""Post-seal examination and individual inference parity. No repeated selection."""
from pathlib import Path
import sys,json
from lock06 import check_locked,digest,check,read
from replay06 import capture,attach,parse,prior
from audit06 import calculate,run,sheet,stats

FROZEN="5b30ec4003e7261766a350b2465c6aa71dafc5b4eeb6110ae67a4b95827052d1"
def suites(root):
    check_locked(root)
    d=root/"satya06"
    check(digest(d/"locked.json")==FROZEN,"Wrong experiment")
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    from satya0 import holdlaw06
    import holdfacts06,holdtransfer06
    sets=dict(law=list(holdlaw06.cases(root)),facts=list(holdfacts06.cases(root)),transfer=list(holdtransfer06.cases(root)))
    check(holdlaw06.fingerprint(sets["law"])=="ca51bdf0a8223498e6bea2c937e225efe512657904eb38da6f8424deb477e60f","Wrong law set")
    training=parse(d/"train.jsonl")+parse(d/"valid.jsonl")
    old=[r for _,rs in prior(root) for r in rs]+parse(root/"satya04/regression.jsonl")
    avoid={s for r in training+old for s in r.get("sections",[])}
    check(not avoid&{s for r in sets["law"] for s in r["sections"]},"Section overlap")
    seen={(r["passage"],r["question"]) for r in training+old}
    for k,rows in sets.items():
        check(len(rows)==dict(law=78,facts=128,transfer=33)[k],"Exam size "+k)
        for r in rows:
            key=r["passage"],r["question"]
            check(key not in seen,"Duplicate pair")
            seen.add(key)
    return sets
def data(root,sets,collect):
    d=root/"satya06"
    manifest=d/"exam-raw.json"
    if collect:
        for k,rows in sets.items():capture(root,rows,"exam-"+k)
        hashes={k:digest(d/("exam-"+k+"-raw.jsonl")) for k in sets}
        if not manifest.exists():manifest.write_text(json.dumps(hashes,indent=2))
    hashes=read(manifest)
    for k,rows in sets.items():
        f=d/("exam-"+k+"-raw.jsonl")
        check(digest(f)==hashes[k],"Different GPU scores")
        yield k,attach(parse(f),rows)

def main(root):
    d=root/"satya06"
    sets=suites(root)
    rows=calculate(root,data(root,sets,"--collect" in sys.argv),"exam")
    losses=[r for r in rows if r["b"]==r["label"]!=r["new"]]
    sheet(d/"新题退步记录.tsv",losses)
    sheet(d/"新题错题与拒答.tsv",[r for r in rows if r["new"]!=r["label"]])
    if "--live" in sys.argv:
        from classify06 import Reader
        reader=Reader(root)
        past=[r for k,items in prior(root) for r in run(root,items)]
        results=[]
        for r in rows+past:
            z=reader.predict(r["passage"],r["question"])
            check(z["choice"]==r["new"] and z["reason"]==r["reason"] and z["candidate_subjects"]==r["spans"]
                 and z["citations"]==[dict(sentence=i,text=s) for i,s in zip(r["refs"],r["quotes"],strict=True)],
                 "Live mismatch "+r["id"])
            results.append(dict(id=r["id"],question=r["question"],**z))
        check(not reader.predict(" ","What?")["model_called"],"Blank passage")
        for p,q in [("Law."," "),("The secretary shall decide. "*420,"What?")]:
            try:reader.predict(p,q)
            except ValueError:pass
            else:raise ValueError("Expected input rejection")
        f=d/"live.jsonl"
        f.write_text("".join(json.dumps(t)+"\n" for t in results))
        (d/"parity.json").write_text(json.dumps(dict(exam=len(rows),prior=len(past),exact=len(results),boundary=3,sha=digest(f)),indent=2))
        print("Individual GPU calls agree:",len(results),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]))
