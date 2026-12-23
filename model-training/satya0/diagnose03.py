"""Reproduce the drop between adjacent 0.2 checkpoints. Old exams are diagnostic only."""
from pathlib import Path
import sys
from collections import Counter
import mlx.core as mx
from tokenizers import Tokenizer
from cases01 import LABELS, digest, read_data
from check01 import read, check
from match02 import load_marked, vectors
from repeat02 import initialize, load_repeat, vectors as repeat
from statutory01 import cases
from stage01 import answer_ids, scores
from train import log_json, measure, tokens


def run(root):
    out=root/"satya03-diagnosis"
    out.mkdir(exist_ok=True)
    mx.set_cache_limit(128*1024*1024)
    earlier,later=root/"satya02-match",root/"satya02-repeat"
    check(digest(earlier/"model.safetensors")==read(later/"config.json")["parent_sha256"],"Wrong lineage")
    t=Tokenizer.from_file(str(earlier/"data/tokenizer.json"))
    old=cases(root/"satya0-v1/data/test.jsonl")
    def length_distribution(texts):
        sizes=sorted(len(a.ids) for a in t.encode_batch(texts))
        return [sizes[0],sizes[len(sizes)//2],sizes[-1]]
    result=dict(law_lengths=length_distribution([i["prompt"] for i in old]))
    for name,branch in (("before",earlier),("after",later)):
        a=read_data(branch/"data","train")
        result[name+"_training"]={"labels":dict(Counter(y for r in a for y in r["label"])),
            "lengths":length_distribution([p for r in a for p in r["prompt"]])}
    for name,branch,loader in [("before",earlier,initialize),("after",later,load_repeat)]:
        net=loader(branch)
        result[name]={"weights":digest(branch/"model.safetensors")}
        ablations = {}
        for framing in ("original","no_preface","hidden"):
            texts=[r["prompt"] for r in old]
            if framing=="no_preface":
                texts=[p[p.index('"'):] for p in texts]
            if framing=="hidden":
                texts=[p.replace(r["quote"],"[omitted]") for p,r in zip(texts,old)]
            for encoding in ("none","single","both"):
                x,pos=repeat(texts,t) if encoding=="both" else vectors(texts,t,encoding=="single")
                raw=scores(net,(x,pos,None),answer_ids(t))
                preds=[LABELS[a.argmax()] if (a==a.max()).sum()==1 else "tie" for a in raw]
                correct=sum(r["label"]==p for p,r in zip(preds,old))
                if framing=="original" and (name,encoding) in (("before","single"),("after","both")):
                    path=root/"satya02-eval"/("match" if name=="before" else "repeat")/"statutes.json"
                    check(preds==[r["prediction"] for r in read(path)],"Old exam did not reproduce")
                ablations[framing+"_"+encoding]=dict(
                    correct=correct,abstain=preds.count("unknown"),ties=preds.count("tie"),
                    labels=[r["label"] for r in old],predictions=preds,logits=raw.tolist())
                print(name,framing,encoding,"correct",correct,"unknown",preds.count("unknown"),flush=True)
        result[name]["ablation"]=ablations
        result[name]["language"]=measure(net,tokens(root/"satya0-v1/data","test"),4)
        print("Language",result[name]["language"],flush=True)
        del net
        mx.clear_cache()
    log_json(out/"diagnosis.json",result)


if __name__=="__main__":
    run(Path(sys.argv[1]))
