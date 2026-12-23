"""Strict holdout replay. Test and baseline scores on the identical text, with explicit sources."""
from pathlib import Path
import json,sys
from collections import defaultdict
from seal05 import check_locked,HELD
from exam05 import suites
from audit05 import parse,runset,stats,export
from route04 import MARK
from cases01 import digest
from check01 import check,read
from corpus05 import U

LOCKED="ea1c7ee702f4d5f28d6bb5c0b55249076464239e79a5a7b990d86e3fa828379d"
def fresh(root,replica=False):
    check_locked(root)
    if not replica:
        check(digest(root/"satya05b/locked.json")==LOCKED,"Decision model changed")
    for f,h in HELD.items():
        check(digest(Path(__file__).with_name(f))==h,"Evaluation set changed")
    import lawfinal05,factsfinal05,outside05
    past=suites(root,replica)
    seen={(r["passage"],r["question"]) for rows in past.values() for r in rows}
    for d,files in [("satya05",["train","valid","checks-raw"]),("satya04",["regression","train-encoded",
           "valid-encoded","gap-train","gap-valid","anchors","rehearsal","exam-law","exam-synthetic"])]:
        for f in files:
            seen.update((r["passage"],r["question"]) for r in parse(root/d/(f+".jsonl")))
    weak={r["text"] for r in parse(root/"satya05b/weak.jsonl")}
    sets=dict(law=lawfinal05.cases(root),outside=outside05.cases(root),facts=factsfinal05.cases(root))
    for k,rows in sets.items():
        check(len(rows)==dict(law=30,outside=48,facts=80)[k],"Blind set length")
        for t in rows:
            key=t["passage"],t["question"]
            check(key not in seen and not weak.intersection(MARK.split(key[0])),"Prompt overlap")
            seen.add(key)
            check(all(1<=i<=len(MARK.split(key[0])) for i in t["sources"]),"Source mismatch")
    return sets

def collect(root,tests):
    from cache05 import cache
    for k,t in tests.items():
        cache(root,t,"final-"+k)
    d=root/"satya05"
    results={k:digest(d/("final-"+k+"-raw.jsonl")) for k in tests}
    (root/"satya05b/raw.json").write_text(json.dumps(results,indent=2))

def evaluate(root,tests):
    d=root/"satya05b"
    res={}
    sets={}
    for k,ts in tests.items():
        name=root/f"satya05/final-{k}-raw.jsonl"
        check(digest(name)==read(d/"raw.json")[k],"Changed raw output")
        data=parse(name)
        for a,t in zip(data,ts,strict=True):
            check(a["passage"]==t["passage"] and a["question"]==t["question"],"Test changed")
            a.update(t)
        rows=runset(root,data)
        sets[k]=rows
        r=stats(rows)
        print(k,len(rows),r["known"],r["groups"],flush=True)
        for v in ("v3","v4","v5","v5b"):
            print(v,r[v])
        r["by_category"]={cat:stats([x for x in rows if x["category"]==cat]) for cat in sorted({x["category"] for x in rows})}
        r["by_label"]={y:stats([x for x in rows if x["label"]==y]) for y in sorted({x["label"] for x in rows})}
        res[k]=r
    export(d/"全新独立验收.tsv",sets)
    export(d/"未通过明细.tsv",{k:[r for r in rs if r["label"]!=r["v5b"]] for k,rs in sets.items()})
    export(d/"有结论缺依据.tsv",{k:[r for r in rs if r["label"]==r["v5b"]!=U
           and sorted(r["expected"])!=sorted(r["cited"])] for k,rs in sets.items()})
    (d/"final.json").write_text(json.dumps(res,indent=2))
    return sets

if __name__=="__main__":
    root=Path(sys.argv[1])
    sets=fresh(root,"--replica" in sys.argv)
    if "--collect" in sys.argv: collect(root,sets)
    evaluate(root,sets)
