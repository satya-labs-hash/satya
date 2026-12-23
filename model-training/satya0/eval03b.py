"""Run development regressions before using the last reserved questions."""
import argparse
from pathlib import Path
import mlx.core as mx
from tokenizers import Tokenizer

from eval03 import EXAMS,suites,grade,predict
from cases01 import read_data,digest,LABELS
from check01 import read,check
from repeat02 import load_repeat
from train import log_json,tokens,measure
import scope03

RESERVED={
    "blindfinal03.py":"37e4c7c4db46dfb59581f043cc33076ec25a0ff2f870de2002a1dc74553ec6bb",
    "lawfinal03.py":"a63de0685b4264038229c23493e22a1c04a44ae9b9770d93b0b95f79532799ba"
}


def reserved(root,sets):
    for name,expected in RESERVED.items():
        check(digest(Path(__file__).with_name(name))==expected,"Changed held out test")
    import blindfinal03,lawfinal03
    source=root/"satya0-v1/data"
    law=lawfinal03.cases(source/"test.jsonl")
    scope=blindfinal03.cases()
    check(len(law)==48 and len(scope)==192,"Unexpected test count")
    sections={i.get("section") for rows,_ in sets.values() for i in rows}
    seen={i["question"] for rows,_ in sets.values() for i in rows}
    if (root/"satya03c/near.json").is_file():
        seen.update(r["prompt"] for r in read(root/"satya03c/near.json")["examples"])
    for path in ("satya01-v1/data","satya01-v2/data","satya01-v3/data","satya02-data",
                 "satya02-repeat/data","satya03/data","satya03b/data","satya03c/data"):
        if not (root/path).exists():
            continue
        for split in ("train","valid"):
            for item in read_data(root/path,split):
                seen.update(item["prompt"])
                sections.add(item.get("section"))
        seen.update(p for p,_ in read_data(root/path,"binary"))
    for split in ("train","valid"):
        raw=(source/(split+".jsonl")).read_text().casefold()
        check(not any(i["quote"].casefold() in raw for i in law),"Overlapping quote")
    for r in law:
        check(r["section"] not in sections,"Repeated section")
        sections.add(r["section"])
    for prefix,rows in (("final_law_",law),("final_scope_",scope)):
        for r in rows:
            dataset=sets.setdefault(prefix+r["category"],[[],2])[0]
            for p,y in zip(r["prompt"],r["label"],strict=True):
                check(p not in seen,"Repeated prompt")
                seen.add(p)
                dataset.append(dict(id=r["id"],question=p,label=y,section=r.get("section"),
                                    quote=r.get("quote")))
    for group,replacement in (("final_no_text","[omitted]"),
                  ("final_unrelated","A county librarian may order protective covers for books.")):
        items=[]
        for r in law:
            p=next(p for p,y in zip(r["prompt"],r["label"]) if y!="unknown")
            check(p.count(r["quote"])==1,"Quote not found")
            items.append(dict(id=r["id"],section=r["section"],question=p.replace(r["quote"],replacement),
                              label="unknown"))
        sets[group]=[items,1]


def run(root,final,reviewed):
    mx.set_cache_limit(128*1024*1024)
    folder=root/("satya03c" if reviewed else "satya03b")
    base=root/"satya03"
    progress=read(folder/"progress.json")
    cfg=read(folder/"config.json")
    check(progress["epoch"]==cfg["epochs"] and progress["weights"]==digest(folder/"model.safetensors"),
          "Unfinished training")
    check(cfg["parent"]==digest(base/"model.safetensors"),"Parent changed")
    sets=suites(root)
    if final:
        reserved(root,sets)
    names=["eval03.py","eval03b.py","scope03.py","corpus03b.py","longtrain03.py","train03.py"]
    if reviewed:
        names.extend(["corpus03c.py","wording03.py"])
    report=dict(threshold=progress["threshold"],labels=LABELS,checksums={**EXAMS,**RESERVED,
                            **{k:digest(Path(__file__).with_name(k)) for k in names}})
    previous=read(base/"evaluation.json")
    for mode,path in (("prior",root/"satya02-repeat"),("first",base),("second",folder)):
        if not final and mode!="second":
            continue
        dest=folder/("eval" if final else "dev")/mode
        dest.mkdir(exist_ok=True,parents=True)
        if mode=="prior":
            net,t=load_repeat(path),Tokenizer.from_file(str(path/"data/tokenizer.json"))
            threshold=None
        else:
            net,t=scope03.load(path)
            threshold=read(path/"progress.json")["threshold"]
        info=report[mode]=dict(weights=digest(path/"model.safetensors"),threshold=threshold,tests={})
        for name,(rows,size) in sets.items():
            if mode!="second" and not name.startswith("final_"):
                k="new" if mode=="first" else "prior"
                check(info["weights"]==previous[k]["weights"],"Changed baseline")
                items=read(base/"eval"/k/f"{name}.json")
                check(all(i["question"]==j["question"] and i["label"]==j["label"]
                          for i,j in zip(items,rows,strict=True)),"Regression text changed")
            else:
                raw,values,strength=predict(net,t,mode,[r["question"] for r in rows],threshold)
                items=[dict(**r,prediction=v,score=s,raw=arr.tolist()) for r,v,s,arr in
                       zip(rows,values,strength,raw,strict=True)]
            stat=info["tests"][name]=grade(items,size)
            log_json(dest/f"{name}.json",items)
            if not final or name.startswith("final_"):
                print(mode,name,stat["correct_known"],"/",stat["known"],"wrong",stat["wrong_known"],
                      "false",stat["false_claim"],"/",stat["unknown"],
                      "whole",stat["passed"],"/",stat["groups"],flush=True)
        if mode=="second" and final:
            info["language"]=measure(net,tokens(root/"satya0-v1/data","test"),4)
        del net
        mx.clear_cache()
    log_json(folder/("evaluation.json" if final else "development.json"),report)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--final",action="store_true")
    p.add_argument("--reviewed",action="store_true")
    args=p.parse_args()
    run(args.root,args.final,args.reviewed)
