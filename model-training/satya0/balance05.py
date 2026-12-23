"""Additional balanced evaluation, commissioned after observing the skew of the first test.
Never used for selection. Keep these strata separate from the initial holdout.
"""
from collections import Counter
from pathlib import Path
import sys,json
from audit05 import runset,export,stats,parse
from final05 import fresh,check,read,digest
from verify05 import checkstats,readtable
from corpus05 import U

def check_more(root,collect=False,replica=False):
    early=fresh(root,replica)
    check(digest(Path(__file__).with_name("balanced05.py"))=="4c4ee31723e43094ae1e623431968e03e2aaf9e9e3767466ff6f0c553a650e2a","Extra test changed")
    from balanced05 import cases
    tests=cases(root)
    d=root/"satya05b"
    quotes={r["passage"] for r in early["outside"]}
    check(not any(x["passage"] in quotes for x in tests),"Prior section")
    if collect:
        from cache05 import cache
        raw=cache(root,tests,"balanced")
    else:
        raw=parse(root/"satya05/balanced-raw.jsonl")
        check(digest(root/"satya05/balanced-raw.jsonl")==read(d/"balanced.json")["raw"],"Recheck raw scores")
    for r,x in zip(raw,tests,strict=True):
        check(r["passage"]==x["passage"] and r["question"]==x["question"],"Missing input")
        r.update(x)
    result=runset(root,raw)
    summary=stats(result)
    summary["raw"]=digest(root/"satya05/balanced-raw.jsonl")
    for key in ("label","category"):
        summary[key]={lab:stats([r for r in result if r[key]==lab]) for lab in sorted({r[key] for r in result})}
    export(d/"三类规定等量复测.tsv",{"balanced":result})
    checkstats(readtable(d/"三类规定等量复测.tsv"),summary)
    if collect:
        from classify05 import Reader
        live=Reader(root)
        for t in result:
            p=live.predict(t["passage"],t["question"])
            check(p["choice"]==t["v5b"] and p["reason"]==t["reason"]
                  and [c["text"] for c in p["citations"]]==t["quotes"],"Live mismatch")
    (d/"balanced.json").write_text(json.dumps(summary,indent=2))
    for key in ("v3","v4","v5","v5b"):
        print(key,summary[key])
        print({k:r[key]["correct"] for k,r in summary["label"].items()})
    print("Changed vs 0.5:",sum(r["v5"]!=r["v5b"] for r in result))

if __name__=="__main__":
    check_more(Path(sys.argv[1]),"--collect" in sys.argv,"--replica" in sys.argv)
