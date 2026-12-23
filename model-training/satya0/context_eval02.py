"""Test the query window change alone with identical checkpoint, tokens and answer labels."""
from pathlib import Path
import sys
import mlx.core as mx
from tokenizers import Tokenizer

from check01 import check,read
from cases01 import LABELS,digest,read_data
from train import log_json
from stage01 import scores,answer_ids
from context02 import context_vectors,window
from repeat02 import load_repeat,vectors


def metric(records,size):
    valid=[r["label"]==r["prediction"] for r in records]
    result={"correct":sum(valid),"n":len(valid),"size":size,"groups":len(valid)//size,
            "whole":sum(all(valid[i:i+size]) for i in range(0,len(valid),size))}
    return result


def rescore(net,tok,items,context,split=None):
    texts=[i["question"] for i in items]
    x,pos=(context_vectors if context else vectors)(texts,tok)
    if context:
        direct,_=vectors(texts,tok)
        check((direct%8192==x%8192).all(),"Changed token IDs")
    if split in ("split","adjacent"):
        from suites02 import revised
        from match02 import pad
        x,pos=pad([revised(row[:p+1].tolist(),tok,split) for row,p in zip(x,pos,strict=True)])
    matrix=scores(net,(x,pos,None),answer_ids(tok))
    rows=[]
    for row,raw in zip(items,matrix,strict=True):
        prediction=LABELS[raw.argmax()] if (raw==raw.max()).sum()==1 else "tie"
        rows.append({**row,"logits":raw.tolist(),"prediction":prediction,
                     "flagged_tokens":int((x[len(rows)]>=tok.get_vocab_size()).sum()),
                     "expanded":context and window(row["question"])!=row["question"]})
    return rows


def run(root):
    import context_holdout02
    mx.set_cache_limit(128*1024*1024)
    src=root/"satya02-repeat"
    directory=root/"satya02-eval"
    dest=directory/"context"
    dest.mkdir(exist_ok=True)
    net=load_repeat(src)
    tokenizer=Tokenizer.from_file(str(src/"data/tokenizer.json"))
    frozen=read(directory/"repeat/followup.json")
    check(frozen["weights"]==digest(src/"model.safetensors"),"Weights differ")
    result={"weights":frozen["weights"],"tests":{},"sources":{f:digest(Path(__file__).with_name(f))
            for f in ("context02.py","context_eval02.py","context_holdout02.py")}}
    seen={p for d in ("satya02-repeat/data","satya02-data","satya01-v3/data","satya01-v2/data","satya01-v1/data")
          for s in ("train","valid") for r in read_data(root/d,s) for p in r["prompt"]}
    for name,report in frozen["tests"].items():
        original=read(directory/"repeat"/(name+".json"))
        seen.update(r["question"] for r in original)
        ids=[i for i,r in enumerate(original) if window(r["question"])!=r["question"]]
        size=4 if "groups_4" in report else (2 if "pairs" in report else 1)
        patched=list(original)
        # Changed-window questions only. In forced-split tests, both paths use the same
        # deliberately altered segmentation, scored separately in the first experiment.
        if ids:
            edited=rescore(net,tokenizer,[original[i] for i in ids],True,name)
            for i,new in zip(ids,edited,strict=True):
                patched[i]=new
            log_json(dest/(name+".json"),patched)
        result["tests"][name]={"before":metric(original,size),"after":metric(patched,size),
                              "window_changes":len(ids)}
        if ids:
            print(name,result["tests"][name],flush=True)
    for name in ("indirect","explicit"):
        raw=[dict(id=r["id"],question=p,label=y,category=name)
             for r in context_holdout02.cases() if r["category"]==name
             for p,y in zip(r["prompt"],r["label"],strict=True)]
        prompts={r["question"] for r in raw}
        check(len(prompts)==len(raw)>=64 and not prompts.intersection(seen),"Duplicate new input")
        seen.update(prompts)
        before=rescore(net,tokenizer,raw,False)
        after=rescore(net,tokenizer,raw,True)
        log_json(dest/(name+"-before.json"),before)
        log_json(dest/(name+".json"),after)
        result["tests"][name]=dict(before=metric(before,2),after=metric(after,2),
                                  window_changes=sum(r["expanded"] for r in after))
        print(name,result["tests"][name],flush=True)
    log_json(dest/"window.json",result)


if __name__=="__main__":
    run(Path(sys.argv[1]))
