"""Recheck the local ledger, report new losses even on the independent set and gate promotion."""
import csv,sys,json
from pathlib import Path
from collections import defaultdict
from lock06c import check_locked,digest,check,read
from retention04 import compare
from verify03 import NAMES
from verify03b import safe
from train04 import parse
from corpus05 import U

def rows(p):
    with p.open(encoding="utf-8-sig") as f:return list(csv.DictReader(f,delimiter="\t"))
def main(root):
    check_locked(root)
    d=root/"satya06c"
    old=compare(root/"satya04/regression.jsonl",d/"old-archive.tsv","0.6c")
    check(old["passes_strict_retention"],"Archive drift")
    parity=read(d/"parity.json")
    check(parity["sha"]==digest(d/"live.jsonl"),"Single-case log drift")
    data=rows(d/"individual-all.tsv")
    check(len(data)==len({(r["原文"],r["问题"]) for r in data})==627,"Repeated items")
    for r,y in zip(data,parse(d/"live.jsonl"),strict=True):
        check((r["编号"],r["原文"],r["问题"],r["0.6c"],r["最终路径"])==
              (safe(y["id"]),safe(y["passage"]),safe(y["question"]),NAMES[y["choice"]],y["reason"]),"Run mismatch")
        check(r["实引"]==str([a["sentence"] for a in y["citations"]]),"Source drift")
    index={(r["原文"],r["问题"]):r for r in data}
    failures=rows(root/"satya05b/所有新题退步记录.tsv")
    check(len(failures)==11,"Wrong regression count")
    for old in failures:
        r=index[old["原文"],old["问题"]]
        check(r["0.6c"]==old["标注"] and r["实引"]==r["应引"] and r["0.5b"]==old["0.5b"],"Old regression")
    pairs=defaultdict(list)
    test=rows(d/"individual-independent.tsv")
    for r in test:pairs[r["编号"]].append(r)
    check(len(pairs)==21,"Wrong stress set")
    rank={"允许":0,"必须":1,"禁止":2,NAMES[U]:3}
    totals={};u=NAMES[U]
    with (d/"21组主体对照.tsv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter="\t")
        w.writerow("题号 规定 原文主体 模型识别 主体完整 适用问题 应答 适用实答 只改主体后 应答变更 变更实答 两问都对 适用引文 法条编号".split())
        count=0
        for k,g in pairs.items():
            r,a=sorted(g,key=lambda r:rank[r["标注"]])
            check(r["原文"]==a["原文"] and r["标注"]!=u==a["标注"],"Not a paired test")
            exact=r["识别主体及句序"]=="1 "+r["标注主体"]
            ok=r["标注"]==r["0.6c"]
            both=ok and a["0.6c"]==u
            count+=int(exact and ok and r["实引"]==r["应引"])
            w.writerow([k,r["原文"],r["标注主体"],r["识别主体及句序"],"是" if exact else "否",r["问题"],r["标注"],r["0.6c"],a["问题"],u,a["0.6c"],"是" if both else "否",r["引文"],r["节号"]])
            for version in ("0.5b","0.6","0.6b","0.6c"):
                tree=totals.setdefault(version,dict(pairs_correct=0,unsupported=0,refused=0,correct=0))
                tree["pairs_correct"]+=int(r[version]==r["标注"] and a[version]==u)
                tree["unsupported"]+=int(a[version]!=u)
                tree["refused"]+=int(r[version]==u)
                tree["correct"]+=int(r[version]==r["标注"])+int(a[version]==u)
    newly_lost=[r["编号"] for r in data if r["0.5b"]==r["标注"]!=r["0.6c"]]
    newly_unsupported=[r["编号"] for r in data if r["0.5b"]==u and r["0.6c"] not in (u,r["标注"])]
    gate=dict(eleven=11,individual=len(data),matched=totals,exact_subject_answer_and_reference=count,
              lost_vs_05b=newly_lost,abstain_to_wrong=newly_unsupported,
              batch_answer_drift=parity["batch_answers_changed"],
              passes_retention=not(newly_lost or newly_unsupported or parity["batch_answers_changed"]))
    (d/"gate.json").write_text(json.dumps(gate,indent=2))
    print(json.dumps(gate,indent=2))
    if "--require-no-loss" in sys.argv and not gate["passes_retention"]:raise SystemExit(1)
if __name__=="__main__":main(Path(sys.argv[1]))
