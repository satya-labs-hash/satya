"""Hold the law, facts and question fixed. Vary only the phrasing preceding the quote."""
import sys
from pathlib import Path
from tokenizers import Tokenizer
import mlx.core as mx
import scope03
from eval03 import predict,grade
from train import log_json
from check01 import read,check
from repeat02 import load_repeat
from cases01 import digest
import statutory01

LEADS={
    "original":None,
    "paraphrase":"Take this provision as controlling, with no other exception applicable. ",
    "extra":"Read the following text with care. ",
    "extra2":"The legal text and a question are presented below. ",
    "short":""
}


def run(root):
    mx.set_cache_limit(128*1024*1024)
    items=statutory01.cases(root/"satya0-v1/data/test.jsonl")
    dest=root/"satya03c"
    result={}
    for mode,path in (("prior",root/"satya02-repeat"),("first",root/"satya03"),("second",dest)):
        if mode=="prior":
            net=load_repeat(path)
            t=Tokenizer.from_file(str(path/"data/tokenizer.json"))
            threshold=None
        else:
            net,t=scope03.load(path)
            threshold=read(path/"progress.json")["threshold"]
        result[mode]={"weights":digest(path/"model.safetensors")}
        original=None
        for name,prefix in LEADS.items():
            texts=[r["prompt"] if name=="original" else prefix+r["prompt"] if name.startswith("extra")
                   else prefix+r["prompt"][r["prompt"].index('"'):] for r in items]
            raw,values,confidence=predict(net,t,mode,texts,threshold)
            if name=="original":
                original=values
            rows=[dict(question=text,label=r["label"],id=r["id"],prediction=y,raw=v.tolist())
                  for text,r,y,v in zip(texts,items,values,raw,strict=True)]
            score=grade(rows,1)
            score["changed"]=sum(u!=v for u,v in zip(original,values))
            result[mode][name]=dict(score=score,rows=rows)
            print(mode,name,score["correct"],"refused",score["missed"],"changed",score["changed"])
        del net
        mx.clear_cache()
    log_json(dest/"framing.json",result)


if __name__=="__main__":
    run(Path(sys.argv[1]))
