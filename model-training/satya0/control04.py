"""Matched full-update experiments. Nothing here is used as the 0.4 decision model."""
from pathlib import Path
import numpy as np
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import sys,json,math
import scope03 as m
from stage01 import answer_ids
from corpus04 import rows
from cases01 import LABELS,digest,read_data
from check01 import read,check
from train import log_json

def data(root,tok):
    def qa(rows):
        text=[p for p,y in rows]
        return (*m.vectors(text,tok),np.array([LABELS.index(y) for p,y in rows],dtype=np.int32))
    folder=root/"satya03c"
    def old(split):
        return [(p,l) for row in read_data(folder/"data",split) for p,l in zip(row["prompt"],row["label"])]
    def cur(split):
        return [(r["passage"]+" "+r["question"],r["label"]) for r in rows(root,split)]
    exams={"new":qa(cur("valid")),"old":qa(old("valid"))}
    for name in ["old_renamed","final_scope_control","final_law_actor","final_law_action","old_law",
                 "final_scope_absent","final_scope_action","final_scope_incidental"]:
        exams[name]=qa([(x["question"],x["label"]) for x in read(folder/"eval/second"/(name+".json"))])
    return qa(cur("train")),qa(old("train")),exams

def measure(net,tok,exams):
    out={}
    for name,ds in exams.items():
        raw=m.predict(net,ds,tok)
        pred,_=m.decode(raw,.90)
        y=ds[2]
        stats=m.summary(pred,y)
        stats["forced"]=int((raw[:,:3].argmax(1)==y).sum())
        out[name]=dict(stats=stats,predictions=pred.tolist(),labels=y.tolist(),logits=raw.tolist())
    return out

def main(root,distinct=False):
    mx.set_cache_limit(128*1024*1024)
    src=root/"satya03c"
    out=root/"satya04/controls"
    out.mkdir(exist_ok=True,parents=True)
    expected=read(src/"progress.json")["weights"]
    check(expected==digest(src/"model.safetensors"),"Source changed")
    net,tok=m.load(src)
    new,old,exams=data(root,tok)
    choices=answer_ids(tok)[:3]
    initial=measure(net,tok,exams)
    if distinct:
        check(initial==read(out/"before.json"),"Frozen scores changed")
    else:
        log_json(out/"before.json",initial)
    del net
    for seed in (409,819):
        rng=np.random.default_rng(seed)
        perm=rng.permutation(len(new[1]))
        core=perm[:1536].reshape(-1,16)
        replay=rng.permutation(len(old[1]))[:1536].reshape(-1,16)
        for mode in (("distinct_new",) if distinct else ("repeat_new","mixed")):
            more=perm[1536:3072].reshape(-1,16) if distinct else replay if mode=="mixed" else core
            net,_=m.load(src)
            net.train()
            opt=optim.AdamW(learning_rate=2e-5,betas=(.9,.95),bias_correction=True,weight_decay=.03)
            grad=nn.value_and_grad(net,m.objective)
            losses=[]
            # The same 16 fresh examples per update, repeated or paired with 16 old ones.
            for j,(i,k) in enumerate(zip(core,more),1):
                alt=old if mode=="mixed" else new
                ids=k
                pos=np.concatenate([new[1][i],alt[1][ids]])
                limit=(int(pos.max())+16)//16*16
                x=np.zeros((32,limit),np.int32)
                for part,(ds,ii) in enumerate(((new,i),(alt,ids))):
                    a=ds[0][ii,:limit]
                    x[16*part:16*(part+1),:a.shape[1]]=a
                y=np.concatenate([new[2][i],alt[2][ids]])
                loss,g=grad(net,mx.array(x),mx.array(pos),mx.array(y),choices)
                g,norm=optim.clip_grad_norm(g,1)
                opt.update(net,g)
                mx.eval(net.parameters(),opt.state,norm,loss)
                if not math.isfinite(loss.item()+norm.item()):
                    raise ValueError("Non-finite")
                losses.append(loss.item())
            score=measure(net,tok,exams)
            info=dict(seed=seed,mode=mode,losses=losses,scores=score,new_indices=core.tolist(),
                      add_indices=more.tolist(),parent=expected,threshold=.9)
            log_json(out/f"{mode}-{seed}.json",info)
            print(seed,mode,[(s,v["stats"]["correct"],v["stats"]["false_claim"]) for s,v in score.items()],flush=True)
            del grad,net,opt
            mx.clear_cache()
    check(expected==digest(src/"model.safetensors"),"Base mutated")


if __name__=="__main__":
    main(Path(sys.argv[1]),"--distinct" in sys.argv)
