"""Count independent task families, regressions and source support from delivered TSVs."""
import json,sys,csv
from collections import Counter,defaultdict
from pathlib import Path
from audit05 import previous
from final05 import fresh,evaluate
from retention04 import compare
from check01 import read,check
from cases01 import digest
from verify03 import NAMES
from route04 import MARK
from corpus05 import U
VERSIONS={"v3":"0.3c","v4":"0.4","v5":"0.5","v5b":"0.5b"}
NO=NAMES[U]

def readtable(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f,delimiter="\t"))

def tally(rows):
    scores={}
    for k,col in VERSIONS.items():
        right=[r for r in rows if r["标注"]==r[col]]
        scores[k]=dict(correct=len(right),supported=sum(r["标注"]!=NO for r in right),
          unsupported=sum(r["标注"]==NO!=r[col] for r in rows),
          refused=sum(r["标注"]!=NO==r[col] for r in rows),
          wrong=sum(r[col] not in (r["标注"],NO) and r["标注"]!=NO for r in rows),
          lost=sum(r["标注"]!=r["0.5b"] for r in right),
          newly_wrong=sum(r[col]==NO and r["0.5b"] not in (NO,r["标注"]) for r in rows))
    return scores

def checkstats(rows,rec):
    check(rec["n"]==len(rows),"Bad row count")
    for k,d in tally(rows).items():
        for stat,n in d.items():
            check(rec[k][stat]==n,"Metric mismatch "+stat+" "+k)

def write(path,rows):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)

def verify(root,replica=False):
    d=root/"satya05b"
    archive=previous(root,replica)
    tests=fresh(root,replica)
    evaluate(root,tests)
    summary=read(d/"final.json")
    old=readtable(d/"旧能力复查.tsv")
    checkstats(old,archive["archive"])
    strict=compare(root/"satya04/regression.jsonl",d/"旧能力复查.tsv","0.5b")
    check(strict["passes_strict_retention"],"Old regression")
    prior=readtable(root/"satya04/旧能力复查.tsv")
    for a,b in zip(old,prior,strict=True):
        check(all(a[k]==b[k] for k in ("题组","编号","原文","问题","标注","0.3c","0.4")),"Not the same comparison bank")
    for k in ("archive","law","synthetic","law_reverse","synthetic_reverse","law_delete","synthetic_delete"):
        check(archive[k]["v4"]["lost"]==archive[k]["v4"]["newly_wrong"]==0,"Archive regression")
    rows=readtable(d/"全新独立验收.tsv")
    for n in tests:
        part=[r for r in rows if r["用途"]==n]
        checkstats(part,summary[n])
        for r,t in zip(part,tests[n],strict=True):
            check(r["标注"]==NAMES[t["label"]],"Changed label")
            refs=[] if r["实际引用句序"]=="无" else [int(i) for i in r["实际引用句序"].split("、")]
            check(" | ".join(MARK.split(t["passage"])[i-1] for i in refs)==r["实际引用原文"],"Wrong quote")
    pooled=[r for r in rows if r["用途"]!="facts"]
    same=defaultdict(list)
    for r in rows:
        if r["用途"]=="facts":
            same[(r["编号"],r["问题"])].append(r)
    changes=[rs for rs in same.values() if len({r["标注"] for r in rs})>1]
    whole={v:sum(all(r[col]==r["标注"] for r in g) for g in changes) for v,col in VERSIONS.items()}
    write(d/"同问不同事实.tsv",[r for g in changes for r in g])
    write(d/"新题由对变错.tsv",[r for r in rows if r["标注"]==r["0.4"]!=r["0.5b"]])
    detail=dict(archive_retention=strict,pooled_statutes=tally(pooled),contrast_groups=len(changes),
                all_correct=whole,statutes_with_changed_prediction=sum(r["0.5"]!=r["0.5b"] for r in pooled),
                count=len(rows),model=digest(d/"locked.json"))
    (d/"checks.json").write_text(json.dumps(detail,indent=2))
    print(detail)

if __name__=="__main__":
    verify(Path(sys.argv[1]),"--replica" in sys.argv)
