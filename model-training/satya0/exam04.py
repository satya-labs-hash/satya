"""Locked exams. Keep user input separate from all labels and provenance."""
import sys,json
from pathlib import Path
from collections import Counter
from cases01 import LABELS,digest,read_data
from check01 import check,read
from route04 import MARK

LOCK="c375fa61f0aa63c1837eb5aff358c9b62966cc3435dc5a6a86fa9515ab0c24d9"
EXAMS={"blind04.py":"bb0ee816cbdc5e8ad98e9ae38bbc7c1bd68171e6710747d863bcac0d9ad76ca4",
       "statutes04.py":"b2380a6cf69b77216409021efcda69f0a9c5f953adb46e894bed98e9e804beee"}

def test_rows(root):
    for f,val in EXAMS.items():
        check(digest(Path(__file__).with_name(f))==val,"Changed independent test")
    import blind04,statutes04
    source=root/"satya0-v1/data"
    law=statutes04.cases(source/"test.jsonl")
    synth=blind04.cases()
    documents={r["section"]:r["text"] for r in map(json.loads,(source/"test.jsonl").read_text().splitlines())}
    old={r["section"] for name in ["old_law","law_actor","law_action","final_law_actor","final_law_action"]
         for r in read(root/"satya03c/eval/second"/(name+".json"))}
    quotes={}
    for item in law:
        for sec,q in zip(item["sections"],item["quotes"],strict=True):
            check(sec not in old and q in documents[sec] and q in item["passage"],"Quote mismatch")
            quotes[sec]=q
    check(len(quotes)==40 and len(old)==108,"Section count")
    for name in ("train","valid"):
        docs=(source/(name+".jsonl")).read_text().casefold()
        check(not any(q.casefold() in docs for q in quotes.values()),"Quotation overlap")
    seen=set()
    for name in ("anchors","train-encoded","valid-encoded","rehearsal","gap-train","gap-valid","regression"):
        for r in map(json.loads,(root/"satya04"/(name+".jsonl")).read_text().splitlines()):
            seen.add(r["passage"]+" "+r["question"])
    for key in ("satya01-v1/data","satya01-v2/data","satya01-v3/data","satya02-data",
                "satya02-repeat/data","satya03/data","satya03b/data","satya03c/data"):
        for sp in ("train","valid"):
            seen.update(q for row in read_data(root/key,sp) for q in row["prompt"])
        seen.update(p for p,_ in read_data(root/key,"binary"))
    seen.update(r["prompt"] for r in read(root/"satya03c/near.json")["examples"])
    for items,size in ((law,80),(synth,480)):
        check(len(items)==size and set(Counter(i["id"] for i in items).values())=={4},"Bad group")
        for r in items:
            p=r["passage"]+" "+r["question"]
            check(p not in seen,"Prompt leakage")
            sentences=MARK.split(r["passage"])
            check(all(1<=s<=len(sentences) for s in r["sources"]) and r["label"] in LABELS,"Source index")
            if "quotes" in r:
                check(list(r["quotes"])==sentences,"Statute offsets changed")
    # Reversal and deletion are diagnostic variants, never independent sample counts.
    tests={"law":law,"synthetic":synth}
    for name,rows in (("law",law),("synthetic",synth)):
        rev=[]
        removed=[]
        for j,r in enumerate(rows):
            s=MARK.split(r["passage"])
            rev.append(dict(r,passage=" ".join(reversed(s)),sources=sorted(len(s)+1-k for k in r["sources"]),
                            position=j))
            if r["label"]!="unknown" and len(r["sources"])==1:
                remaining=" ".join(a for i,a in enumerate(s,1) if i not in r["sources"])
                if remaining:
                    removed.append(dict(r,passage=remaining,label="unknown",sources=[],position=j))
        tests[name+"_reverse"]=rev
        tests[name+"_delete"]=removed
    return tests

def collect(root,replica=False):
    if not replica:
        check(digest(root/"satya04/selected.json")==LOCK,"Weights not frozen")
    from extract04 import extract,load
    import binding04
    params,t,config=binding04.load(root)
    suites=test_rows(root)
    net,tok=load(root)
    for name,items in suites.items():
        data=[dict(passage=r["passage"],question=r["question"]) for r in items]
        extract(net,tok,data)
        prev=binding04.original(data,config)
        for r,x in zip(data,prev,strict=True):
            r["previous"]=x
        dest=root/"satya04"/("exam-"+name+".jsonl")
        dest.write_text("".join(json.dumps(r)+"\n" for r in data))
        print(name,len(items),Counter(d["route"] for d in data),flush=True)

if __name__=="__main__":
    collect(Path(sys.argv[1]),"--replica" in sys.argv)
