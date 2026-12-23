"""Compare the end-user interface with separately batched evaluation."""
from pathlib import Path
import sys,json
from classify04 import Reader
from verify04 import infer,parse,load,test_rows,check

def run(root):
    model=Reader(root)
    reader=load(root)
    cases=test_rows(root)
    successful=0
    for name in ("law","synthetic"):
        records=infer(parse(root/f"satya04/exam-{name}.jsonl"),reader)
        for j,row in enumerate(records):
            if name=="synthetic" and j%9 and row["reason"]!="different_directions":
                continue
            r=model.predict(row["passage"],row["question"])
            check(r["choice"]==row["prediction"],"Runtime decision mismatch")
            check(r["reason"]==row["reason"],"Runtime reason mismatch")
            if r["choice"]!="unknown":
                check([q["fragment"] for q in r["citations"]]==row["quotes_returned"],"Wrong CLI citation")
            else:
                check(not r["citations"],"Abstention reported as decision")
            successful+=1
    check(model.predict("","Is this permitted?")["model_called"] is False,"Empty guard")
    try:
        model.predict("The evidence was inconclusive. "*300,"Is this permitted?")
    except ValueError as exc:
        check("truncat" in str(exc).lower(),"Unexpected length error")
    else:
        raise AssertionError("Silently accepted oversized input")
    print("Matched live answers, routing and citations:",successful,"empty and oversize checks passed")

if __name__=="__main__":
    run(Path(sys.argv[1]))
