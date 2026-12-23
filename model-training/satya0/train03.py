"""Local fine-tuning on labelled scope pairs with regulatory language and actor replay."""
import argparse
import math
from pathlib import Path
import shutil
import time
import json

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_unflatten
import numpy as np
from tokenizers import Tokenizer

from cases01 import LABELS, digest, read_data
from check01 import read,check
import scope03 as mod
from stage01 import answer_ids,batches
from rights import OPTIONS,pack,objective
from train import tokens,loss_on_model,checkpoint,record,log_json


def encode(data,split,t):
    rows=read_data(data,split)
    prompts=[p for r in rows for p in r["prompt"]]
    y=np.array([LABELS.index(a) for r in rows for a in r["label"]],dtype=np.int32)
    return *mod.vectors(prompts,t),y


def select(raw,gold):
    rows=[]
    for threshold in (.35,.5,.6,.7,.8,.9,.95,.98,.99,.995,.999):
        y,_=mod.decode(raw,threshold)
        row=mod.summary(y,gold)
        # Experimental selection cost. Do not allow a no-answer policy to win.
        coverage=1-row["missed"]/row["known"]
        gain=row["correct_known"]-3*(row["false_claim"]+row["wrong_known"])
        row.update(threshold=threshold,utility=gain,coverage=coverage)
        rows.append(row)
    keep=[r for r in rows if r["coverage"]>=.75]
    best=max(keep or rows,key=lambda r:(r["utility"],-r["false_claim"],r["correct_known"],r["threshold"]))
    return best,rows


def run(root,resume,second=False,reviewed=False):
    mx.set_cache_limit(128*1024*1024)
    second=second or reviewed
    prior=root/("satya03" if second else "satya02-repeat")
    run=root/("satya03c" if reviewed else "satya03b" if second else "satya03")
    data=run/"data"
    t=Tokenizer.from_file(str(prior/"data/tokenizer.json"))
    rng_seed=877
    cfg=dict(model=read(prior/"config.json")["model"],parent=digest(prior/"model.safetensors"),
             tokenizer=digest(prior/"data/tokenizer.json"),encoder=digest(Path(mod.__file__)),
             dataset=digest(data/"manifest01.json"),seed=rng_seed,batch=32,epochs=3,peak_lr=.000075,
             selection="maximize correct supported minus 3 per false decision, >=75% positive coverage",
             labels=LABELS[:3],support="logit for a sufficient basis in the supplied text")
    parent_record=(prior/"progress.json" if second else root/"satya02-eval/repeat/followup.json")
    check(cfg["parent"]==read(parent_record)["weights"],"Unexpected parent")
    if second:
        cfg.update(peak_lr=.000055)
    if reviewed:
        cfg.update(long_mark_dropout=.15)
    train=encode(data,"train",t)
    valid=encode(data,"valid",t)
    old=pack([read_data(data,"binary")],t)
    language=tokens(root/"satya0-v1/data","train")
    options=answer_ids(t)[:3]
    binary=answer_ids(t,OPTIONS)
    model=mod.load(prior)[0] if second else mod.initialize(prior,rng_seed)
    opt=optim.AdamW(learning_rate=cfg["peak_lr"],betas=(.9,.95),bias_correction=True,weight_decay=.03)
    gradients=[nn.value_and_grad(model,f) for f in (mod.objective,objective,loss_on_model)]
    n=(len(train[1])+len(old[1]))//32
    total=(n+n//8)*cfg["epochs"]
    if resume:
        check(json.loads(json.dumps(cfg))==read(run/"config.json"),"Settings changed")
        arrays,meta=mx.load(str(run/"resume.safetensors"),return_metadata=True)
        saved=tree_unflatten(list(arrays.items()))
        model.update(saved["net"],strict=True)
        opt.state=saved["opt"]
        state=json.loads(meta["progress"])
        check(int(opt.state["step"].item())==state["steps"],"Step mismatch")
    else:
        check(not (run/"config.json").exists(),"Choose --resume or a new run")
        shutil.copyfile(prior/"data/tokenizer.json",data/"tokenizer.json")
        state=dict(epoch=0,steps=0,best_epoch=0,best=-1e9)
        log_json(run/"config.json",cfg)
        checkpoint(run/"resume.safetensors",model,opt,state)
    print("Training shapes",train[0].shape,valid[0].shape,"total steps",total,flush=True)
    for epoch in range(state["epoch"]+1,cfg["epochs"]+1):
        start=time.monotonic()
        rng=np.random.default_rng(epoch+rng_seed)
        plan=[(kind,ids) for kind,ds in enumerate((train,old)) for ids in batches(ds,rng,32)]
        rng.shuffle(plan)
        plan=[it for j,task in enumerate(plan,1) for it in ([task,(2,None)] if j%8==0 else [task])]
        model.train()
        losses=[]
        for j,(kind,ids) in enumerate(plan,1):
            step=state["steps"]+1
            opt.learning_rate=cfg["peak_lr"]*min(step/32,1)*(.55+.45*math.cos(math.pi*max(step-32,0)/(total-32)))
            if kind==2:
                positions=rng.integers(0,len(language)-128,(4,1))+np.arange(129)
                loss,grad=gradients[2](model,mx.array(language[positions]))
            else:
                x,pos,y=(train,old)[kind]
                limit=(int(pos[ids].max())+16)//16*16
                inputs=x[ids,:limit]
                if reviewed and kind==0:
                    # Retain every token. Randomly hide some word-match hints on long inputs.
                    mask=(pos[ids,None]>55)&(rng.random(inputs.shape)<cfg["long_mark_dropout"])
                    inputs=np.where(mask,inputs%t.get_vocab_size(),inputs)
                loss,grad=gradients[kind](model,mx.array(inputs),mx.array(pos[ids]),
                                         mx.array(y[ids]),(options,binary)[kind])
            grad,norm=optim.clip_grad_norm(grad,1)
            opt.update(model,grad)
            mx.eval(model.parameters(),opt.state,loss,norm)
            if not math.isfinite(loss.item()) or not math.isfinite(norm.item()):
                raise ValueError("Non-finite update")
            if kind==0:
                losses.append(loss.item())
            state["steps"]=step
            if j%66==0 or j==len(plan):
                record(run,dict(epoch=epoch,step=step,total=total,scope_loss=round(float(np.mean(losses)),5),
                                elapsed=round(time.monotonic()-start,1)))
                losses=[]
        raw=mod.predict(model,valid,t)
        best,curve=select(raw,valid[2])
        log_json(run/f"validation-{epoch}.json",dict(grid=curve,logits=raw.tolist(),selected=best))
        if best["coverage"]>=.75 and best["utility"]>state["best"]:
            state.update(best=best["utility"],threshold=best["threshold"],best_epoch=epoch)
            tmp=run/"selected.safetensors"
            model.save_weights(str(tmp))
            tmp.replace(run/"model.safetensors")
            state["weights"]=digest(run/"model.safetensors")
        state["epoch"]=epoch
        checkpoint(run/"resume.safetensors",model,opt,state)
        record(run,dict(epoch=epoch,valid=best,selected=state["best_epoch"]))
        log_json(run/"progress.json",state)
    check(state["best_epoch"]>0,"No checkpoint satisfied the coverage floor")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--resume",action="store_true")
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--second",action="store_true")
    mode.add_argument("--reviewed",action="store_true")
    args=p.parse_args()
    run(args.root,args.resume,args.second,args.reviewed)
