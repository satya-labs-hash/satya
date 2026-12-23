"""Frozen follow-up exam. Scores the extra candidate and rechecks all earlier stresses."""
from collections import Counter
import sys
from pathlib import Path
import mlx.core as mx
from tokenizers import Tokenizer

from actor_eval01 import evaluate_groups
from audit01 import grade
from cases01 import LABELS,digest,read_data
from check01 import check,read,recount
from evaluate02 import load_run
from match02 import vectors
from repeat02 import load_repeat,vectors as repeated_vectors
from rights import assess,pack,OPTIONS
from stage01 import scores,answer_ids
from suites02 import data,diagnostics,novel_structure,consistency,revised
from train import log_json
from match02 import pad


def paper(root):
    check(digest(Path(__file__).with_name("sealed02.py"))==
          "f0292df61019a175f1d15f0a9138aa7767cf8e8a65207adc7f7f03a635c7bf3b","Exam changed")
    import sealed02
    all_rows = sealed02.cases()
    exams = {"new_"+k:[row for row in all_rows if row["category"]==k]
             for k in ("ordinary","repeat","absent")}
    check(len(all_rows)==192 and all(len(v)==64 for v in exams.values()),"Unexpected sealed set")
    seen = set()
    for folder in ("satya02-repeat/data","satya02-data","satya01-v1/data","satya01-v2/data","satya01-v3/data"):
        for split in ("train","valid"):
            seen.update(p for row in read_data(root/folder,split) for p in row["prompt"])
        seen.update(p for p,_ in read_data(root/folder,"binary"))
    for rows in exams.values():
        questions = [p for r in rows for p in r["prompt"]]
        check(len(questions)==len(set(questions))==128 and not seen.intersection(questions),
              "Overlap with previous material")
        seen.update(questions)
    return exams


def test(net,tok,mode,name,rows,folder):
    texts=[p for row in rows for p in row["prompt"]]
    if mode=="repeat":
        x,pos=repeated_vectors(texts,tok)
    else:
        x,pos=vectors(texts,tok,active=mode in ("match","suppress"))
    if name in ("adjacent","split"):
        x,pos=pad([revised(row[:n+1].tolist(),tok,name) for row,n in zip(x,pos,strict=True)])
    raw=scores(net,(x,pos,None),answer_ids(tok))
    items=[]
    for row in rows:
        for prompt,answer in zip(row["prompt"],row["label"],strict=True):
            i=len(items)
            score=raw[i]
            prediction=LABELS[int(score.argmax())] if (score==score.max()).sum()==1 else "tie"
            items.append(dict(id=row["id"],category=row["category"],label=answer,question=prompt,
                              prediction=prediction,logits=score.tolist(),
                              flagged_tokens=int((x[i]>=(tok.get_vocab_size())).sum())))
    stats=grade(items,[r["prediction"] for r in items],name!="statutes")
    if name!="statutes":
        stats["categories"]={}
        for k in {r["category"] for r in items}:
            sub=[it for it in items if it["category"]==k]
            stats["categories"][k]=grade(sub,[it["prediction"] for it in sub],True)
    if name in ("unseen","prior64","renamed","original160",*diagnostics_keys,*consistency_keys):
        stats.update(evaluate_groups(items))
    log_json(folder/f"{name}.json",items)
    recount(folder/f"{name}.json",stats)
    print(mode,name,stats["correct"],stats.get("both_correct"),stats.get("all_4_correct"),flush=True)
    return stats


diagnostics_keys = ("original","familiar","high","low","multi","first","second","swapped","adjacent","split")
consistency_keys = ("known_names","new_names","shared_name","extra_text","repeated_names")


def run(root):
    mx.set_cache_limit(128*1024*1024)
    candidate=root/"satya02-repeat"
    cfg=read(candidate/"config.json")
    progress=read(candidate/"progress.json")
    check(progress["epoch"]==cfg["epochs"]==3 and progress["steps"]==1296,"Incomplete model")
    check(cfg["parent_sha256"]==digest(root/"satya02-match/model.safetensors"),"Wrong parent")
    check(cfg["tokenizer_sha256"]==digest(candidate/"data/tokenizer.json"),"Tokenizer mismatch")
    check(cfg["data_sha256"]==digest(candidate/"data/manifest01.json"),"Manifest mismatch")
    sealed=paper(root)
    checks={**diagnostics(root),**data(root),**consistency(),"distractor":novel_structure()}
    for mode in ("old","raw","match","suppress","repeat"):
        dest=root/"satya02-eval"/mode
        dest.mkdir(parents=True,exist_ok=True)
        if mode in ("repeat","suppress"):
            base=candidate
            net=load_repeat(base)
            tok=Tokenizer.from_file(str(base/"data/tokenizer.json"))
        else:
            base,net,tok=load_run(root,mode)
        record={"tests":{}, "weights":digest(base/"model.safetensors"),
                "checksums":{n:digest(Path(__file__).with_name(n)) for n in
                             ("sealed02.py","final02.py","repeat02.py","suites02.py")}}
        tasks=dict(sealed)
        if mode=="repeat":
            tasks.update(checks)
        elif mode=="suppress":
            tasks.update({k:checks[k] for k in ("repeated_names","missing","unseen")})
        for name,rows in tasks.items():
            record["tests"][name]=test(net,tok,mode,name,rows,dest)
        if mode=="repeat":
            previous=read(root/"satya0-rights-v1/permission-reversal.json")["pairs"]
            stats, raw=assess(net,pack(previous,tok),answer_ids(tok,OPTIONS))
            record["legacy"]=stats
            log_json(dest/"legacy.json",dict(scores=raw,pairs=previous))
        log_json(dest/"followup.json",record)
        del net
        mx.clear_cache()


if __name__=="__main__":
    run(Path(sys.argv[1]))
