"""Independent legal-language tests. Keep blind test input and labels separate."""
import sys,json
from pathlib import Path
from collections import Counter
from cases01 import LABELS,digest,read_data
from freeze05 import config,HOLD
from check01 import check,read
from train04 import parse
from route04 import MARK

LOCK="d4262cbddebf2298262dbee67b1af344908a274c046f7bdc80afff26bab39b25"

def suites(root,replica=False):
    config(root)
    if not replica:
        check(digest(root/"satya05/locked.json")==LOCK,"Frozen settings changed")
    for file,h in HOLD.items():
        check(digest(Path(__file__).with_name(file))==h,"Unseen test modified")
    import holdlaw05,holdfacts05
    cases=dict(law=holdlaw05.cases(root),facts=holdfacts05.cases(root))
    existing=set()
    for name in ["train","valid","checks-raw"]:
        existing.update(row["passage"]+" "+row["question"] for row in parse(root/f"satya05/{name}.jsonl"))
    for n in ["train-encoded","valid-encoded","rehearsal","gap-train","gap-valid","anchors",
              "regression","exam-law","exam-synthetic","exam-law_reverse","exam-law_delete",
              "exam-synthetic_reverse","exam-synthetic_delete"]:
        existing.update(r["passage"]+" "+r["question"] for r in parse(root/f"satya04/{n}.jsonl"))
    for key in ("satya01-v1/data","satya01-v2/data","satya01-v3/data","satya02-data",
                "satya02-repeat/data","satya03/data","satya03b/data","satya03c/data"):
        for sp in ("train","valid"):
            existing.update(q for r in read_data(root/key,sp) for q in r["prompt"])
        existing.update(q for q,_ in read_data(root/key,"binary"))
    existing.update(r["prompt"] for r in read(root/"satya03c/near.json")["examples"])
    used={r["section"] for n in ["old_law","law_actor","law_action","final_law_actor","final_law_action"]
          for r in read(root/f"satya03c/eval/second/{n}.json")}
    import statutes04
    source=root/"satya0-v1/data"
    for r in statutes04.cases(source/"test.jsonl"):
        used.update(r["sections"])
    held={r["section"]:r["text"] for r in parse(source/"test.jsonl")}
    other="\n".join(r["text"].casefold() for split in ("train","valid")
                    for r in parse(source/(split+".jsonl")))
    check(len(used)==148,"Prior sections incorrect")
    unique=set()
    for k,rows in cases.items():
        for r in rows:
            p=r["passage"]+" "+r["question"]
            check(p not in existing,"Duplicate prompt")
            existing.add(p)
            parts=MARK.split(r["passage"])
            check(r["label"] in LABELS and all(1<=t<=len(parts) for t in r["sources"]),"Invalid key")
            if k=="law":
                for sec,t in zip(r["sections"],parts,strict=True):
                    check(sec not in used and t in held[sec] and t.casefold() not in other,"Quote overlap")
                    unique.add(sec)
    check(len(unique)==24 and len(cases["law"])==51 and len(cases["facts"])==96,"Missing rows")
    return cases

if __name__=="__main__":
    root=Path(sys.argv[1])
    tests=suites(root,"--replica" in sys.argv)
    from cache05 import cache
    for k,rows in tests.items():
        cache(root,rows,"blind-"+k)
