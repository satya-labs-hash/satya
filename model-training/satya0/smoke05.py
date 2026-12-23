"""Re-run every fresh item through the one-at-a-time public Python interface."""
import csv,sys
from pathlib import Path
from classify05 import Reader
from verify03 import NAMES
from verify03b import safe
from check01 import check
from final05 import fresh,evaluate
from checks05 import cases

def run(root,replica=False):
    reader=Reader(root)
    sets=evaluate(root,fresh(root,replica))
    count=0
    for k,rows in sets.items():
        for t in rows:
            out=reader.predict(t["passage"],t["question"])
            check(out["choice"]==t["v5b"] and out["reason"]==t["reason"],"Runtime decision drift "+t["id"])
            check([r["sentence"] for r in out["citations"]]==t["cited"],"Runtime sentence mismatch")
            check([r["text"] for r in out["citations"]]==t["quotes"],"Runtime text mismatch")
            count+=1
    visible=list(cases())
    for t in visible:
        out=reader.predict(t["passage"],t["question"])
        check(out["choice"]==t["label"] and [s["sentence"] for s in out["citations"]]==t["sources"],
              "Failed explicit control")
    check(not reader.predict(" ","May I?")["model_called"],"Empty guard")
    for p,q in [("A notice was sent. ",""),("No record of the filing. "*300,"May I file?")]:
        try:
            reader.predict(p,q)
        except ValueError as exc:
            check("Missing" in str(exc) or "truncat" in str(exc).lower(),"Unexpected rejection")
        else:
            raise AssertionError("Expected input rejection")
    print("Live matches:",count,"explicit checks:",len(visible),"input guards: 3")

if __name__=="__main__":
    run(Path(sys.argv[1]),"--replica" in sys.argv)
