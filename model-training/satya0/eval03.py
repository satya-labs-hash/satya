"""Matched evaluations. Run only after selection. The supplied text is the entire input."""
import json
from pathlib import Path
import sys
import numpy as np
import mlx.core as mx
from tokenizers import Tokenizer

import scope03
from cases01 import read_data, LABELS, digest
from check01 import read,check
from context02 import context_vectors
from repeat02 import load_repeat
from match02 import load_marked,vectors as single
from stage01 import scores,answer_ids
from train import log_json,measure,tokens

EXAMS={"lawhold03.py":"915a0c1c90cbb5c152d90df399839541869d87b060155b525320b82450a1ff34",
       "blind03.py":"46f71e16c5ddce8e729fe5fc3b0aa244665a05aca33baed34f8c221fdca6b16a"}


def suites(root):
    for name,expected in EXAMS.items():
        check(digest(Path(__file__).with_name(name))==expected,"Exam changed")
    import lawhold03, blind03, statutory01
    statutory=root/"satya0-v1/data"
    law=lawhold03.cases(statutory/"test.jsonl")
    old=statutory01.cases(statutory/"test.jsonl")
    check(not {r["section"] for r in law}&{r["section"] for r in old},"Repeated statutory sections")
    for split in ("train","valid"):
        material=(statutory/(split+".jsonl")).read_text().casefold()
        check(not any(r["quote"].casefold() in material for r in law),"Verbatim quote shared")
    synthetic=blind03.cases()
    seen=set()
    for folder in ("satya01-v1/data","satya01-v2/data","satya01-v3/data","satya02-data",
                   "satya02-repeat/data","satya03/data"):
        for split in ("train","valid"):
            seen.update(p for r in read_data(root/folder,split) for p in r["prompt"])
        seen.update(p for p,_ in read_data(root/folder,"binary"))
    sets={}
    for prefix,rows in (("law",law),("scope",synthetic)):
        for name in sorted({r["category"] for r in rows}):
            items=[]
            for r in rows:
                if r["category"]!=name:
                    continue
                for p,v in zip(r["prompt"],r["label"],strict=True):
                    check(p not in seen,"Prompt overlap")
                    seen.add(p)
                    items.append(dict(question=p,label=v,id=r["id"],section=r.get("section"),
                                      quote=r.get("quote")))
            sets[prefix+"_"+name]=[items,2]
    sets["old_law"]=[[dict(question=r["prompt"],label=r["label"],section=r["section"],
                            id=r["id"],quote=r["quote"]) for r in old],1]
    sets["no_preface"]=[[dict(question=r["prompt"][r["prompt"].index('"'):],label=r["label"],
                               id=r["id"]) for r in old],1]
    for name,clause in (("no_text","[omitted]"),("unrelated","A park visitor may choose the colour of a picnic blanket.")):
        held=[]
        for row in law:
            idx=next(j for j,y in enumerate(row["label"]) if y!="unknown")
            text=row["prompt"][idx]
            check(text.count(row["quote"])==1,"No matching quote")
            held.append(dict(question=text.replace(row["quote"],clause),label="unknown",id=row["id"]))
        sets[name]=[held,1]
    for name in ("renamed","original160","prior64","unseen","new_ordinary","new_repeat",
                 "new_absent","third","same","missing","repeated_names","wording","independent"):
        path=root/"satya02-eval/repeat"/f"{name}.json"
        sets["old_"+name]=[[dict(question=r["question"],label=r["label"],id=r["id"])
                              for r in read(path)],4 if name in ("renamed","original160","prior64","unseen","repeated_names") else 2]
    return sets


def grade(items,size):
    pred=[LABELS.index(r["prediction"]) if r["prediction"] in LABELS else 3 for r in items]
    y=[LABELS.index(r["label"]) for r in items]
    perf=scope03.summary(pred,y)
    # A tie is safe with respect to overreach but is not a correct unknown answer.
    ok=[r["prediction"]==r["label"] for r in items]
    perf.update(tie=sum(r["prediction"]=="tie" for r in items),correct=sum(ok),size=size,
                groups=len(items)//size,passed=sum(all(ok[i:i+size]) for i in range(0,len(items),size)))
    return perf


def predict(net,tok,mode,texts,threshold):
    if mode in ("match","prior"):
        x,pos=single(texts,tok) if mode=="match" else context_vectors(texts,tok)
        raw=scores(net,(x,pos,None),answer_ids(tok))
        values=[LABELS[v.argmax()] if (v==v.max()).sum()==1 else "tie" for v in raw]
        return raw,values,[None]*len(values)
    x,pos=scope03.vectors(texts,tok)
    raw=scope03.predict(net,(x,pos),tok)
    decisions,strength=scope03.decode(raw,threshold)
    return raw,[LABELS[y] for y in decisions],strength.tolist()


def run(root):
    mx.set_cache_limit(128*1024*1024)
    folder=root/"satya03"
    cfg=read(folder/"config.json")
    progress=read(folder/"progress.json")
    check(progress["epoch"]==cfg["epochs"] and progress["weights"]==digest(folder/"model.safetensors"),
          "Unfinished run")
    check(cfg["parent"]==digest(root/"satya02-repeat/model.safetensors"),"Wrong parent")
    sets=suites(root)
    result={"checksums":{**EXAMS,"eval03.py":digest(Path(__file__))},
            "threshold":progress["threshold"],"labels":LABELS}
    for mode,base in (("match",root/"satya02-match"),("prior",root/"satya02-repeat"),("new",folder)):
        dest=folder/"eval"/mode
        dest.mkdir(parents=True,exist_ok=True)
        if mode=="new":
            net,tok=scope03.load(folder)
        else:
            net=(load_repeat if mode=="prior" else load_marked)(base)
            tok=Tokenizer.from_file(str(base/"data/tokenizer.json"))
        result[mode]=dict(weights=digest(base/"model.safetensors"),tests={})
        for name,(rows,size) in sets.items():
            raw,decisions,strength=predict(net,tok,mode,[a["question"] for a in rows],progress["threshold"])
            items=[dict(**r,prediction=p,raw=v.tolist(),score=s)
                   for r,p,v,s in zip(rows,decisions,raw,strength,strict=True)]
            if name=="old_law" and mode!="new":
                source=root/"satya02-eval"/("match" if mode=="match" else "repeat")/"statutes.json"
                check(decisions==[r["prediction"] for r in read(source)],"Old statutory baseline changed")
            score=grade(items,size)
            result[mode]["tests"][name]=score
            log_json(dest/f"{name}.json",items)
            print(mode,name,score["correct_known"],"/",score["known"],"false",score["false_claim"],
                  "/",score["unknown"],"whole",score["passed"],"/",score["groups"],flush=True)
        if mode=="new":
            result[mode]["language"]=measure(net,tokens(root/"satya0-v1/data","test"),4)
        del net
        mx.clear_cache()
    log_json(folder/"evaluation.json",result)


if __name__=="__main__":
    run(Path(sys.argv[1]))
