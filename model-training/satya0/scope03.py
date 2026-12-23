"""Satya-0.3. Independent support and modality predictions from a shared encoder."""
from collections import Counter
from pathlib import Path
import json
import re

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from tokenizers import Tokenizer

from cases01 import LABELS,SUFFIX,digest
from context02 import window
from match02 import pad,WORD,BOUNDARY
from model import Config
from repeat02 import RepeatSatya, load_repeat
from stage01 import answer_ids


def normalized(word):
    """Conservative alignment of English inflections, not an outcome rule."""
    word=word.casefold()
    if len(word)>4 and word.endswith("ies"):
        return word[:-3]+"y"
    if len(word)>5 and word.endswith("ing"):
        word=word[:-3]
        if len(word)>2 and word[-1]==word[-2] and word[-1] in "mptnr":
            word=word[:-1]
    elif len(word)>4 and word.endswith("ed"):
        word=word[:-2]
    elif len(word)>4 and word.endswith("s") and not word.endswith(("ss","us","is")):
        word=word[:-1]
    if len(word)>3 and word.endswith("e"):
        word=word[:-1]
    return word


def flag_tokens(prompt,encoded,vocab,aligned=True):
    # Preserve all supplied text. No test metadata, role offsets or gold labels enter here.
    stops=list(BOUNDARY.finditer(window(prompt)))
    if not stops or not aligned:
        return encoded.ids
    boundary=stops[-1].end()
    terms=list(WORD.finditer(prompt))
    keys=[normalized(m[0]) for m in terms]
    before=Counter(k for k,m in zip(keys,terms) if m.start()<boundary)
    query=set(k for k,m in zip(keys,terms) if m.start()>=boundary)
    spans=[]
    for k,m in zip(keys,terms):
        if m.start()<boundary:
            flag=min(2,before[k]) if k in query else 0
        else:
            flag=3 if k in before else 4
        if flag:
            spans.append((m.start(),m.end(),flag))
    result=[]
    i=0
    for tok,(a,b) in zip(encoded.ids,encoded.offsets,strict=True):
        while i<len(spans) and spans[i][1]<=a:
            i+=1
        flag=spans[i][2] if i<len(spans) and spans[i][0]<b else 0
        result.append(tok+flag*vocab)
    return result


def vectors(prompts,tok,aligned=True):
    texts=[p.strip() for p in prompts]
    if not all(texts):
        raise ValueError("Empty prompt")
    enc=tok.encode_batch([s+SUFFIX for s in texts])
    return pad([flag_tokens(s,e,tok.get_vocab_size(),aligned) for s,e in zip(texts,enc,strict=True)])


class ScopeSatya(RepeatSatya):
    def __init__(self,config):
        super().__init__(config)
        self.query_marks=mx.random.normal((2,config.width))*.015
        self.coverage=mx.random.normal((config.width,))*.01
        self.offset=mx.zeros((1,))

    def representations(self,ids):
        if not 0<ids.shape[1]<=self.context:
            raise ValueError("Overlong sequence")
        marks=mx.concatenate([mx.zeros_like(self.marker)[None,:],self.marker[None,:],
                              self.repeated[None,:],self.query_marks],axis=0)
        x=self.embedding[ids%self.vocab]+marks[ids//self.vocab]
        for block in self.blocks:
            x=block(x)
        return self.norm(x)

    def heads(self,x,positions,choices):
        rep=self.representations(x)[mx.arange(x.shape[0]),positions]
        status=rep@self.embedding[choices].T
        support=rep@self.coverage+self.offset
        return mx.concatenate([status,support[:,None]],axis=1)


def objective(net,x,positions,y,options):
    output=net.heads(x,positions,options)
    stated=(y!=3).astype(mx.float32)
    support=mx.logaddexp(0,output[:,3])-stated*output[:,3]
    status=nn.losses.cross_entropy(output[:,:3],mx.minimum(y,2))
    return (support+status*stated).mean()


def initialize(prior,seed):
    orig=load_repeat(prior)
    cfg=json.loads((prior/"config.json").read_text())
    mx.random.seed(seed)
    net=ScopeSatya(Config(**cfg["model"]))
    net.update(orig.parameters(),strict=True)
    mx.eval(net.parameters())
    return net


def load(run):
    cfg=json.loads((run/"config.json").read_text())
    if cfg["encoder"]!=digest(Path(__file__)) or digest(run/"data/tokenizer.json")!=cfg["tokenizer"]:
        raise ValueError("Encoder or tokenizer differs")
    net=ScopeSatya(Config(**cfg["model"]))
    net.load_weights(str(run/"model.safetensors"),strict=True)
    net.eval()
    mx.eval(net.parameters())
    return net,Tokenizer.from_file(str(run/"data/tokenizer.json"))


def predict(net,packed,tok):
    net.eval()
    x,pos=packed[:2]
    out=[]
    choices=answer_ids(tok)[:3]
    for j in range(0,len(pos),32):
        limit=((int(pos[j:j+32].max())+16)//16)*16
        out.extend(net.heads(mx.array(x[j:j+32,:limit]),mx.array(pos[j:j+32]),choices).tolist())
    res=np.asarray(out)
    if not np.isfinite(res).all():
        raise ValueError("Invalid model output")
    return res


def decode(raw,threshold):
    # Mark unknown if the supplied material does not support this specific decision.
    # The score is an uncalibrated product, not a probability of legal correctness.
    raw=np.asarray(raw)
    odds=1/(1+np.exp(-np.clip(raw[:,3],-80,80)))
    top=raw[:,:3].max(axis=1)
    prob=1/np.exp(raw[:,:3]-top[:,None]).sum(axis=1)
    score=odds*prob
    y=raw[:,:3].argmax(axis=1)
    y[(score<threshold)|((raw[:,:3]==top[:,None]).sum(axis=1)>1)]=3
    return y,score


def summary(pred,gold):
    pred,gold=np.array(pred),np.array(gold)
    known=gold!=3
    answered=pred!=3
    return dict(known=int(known.sum()),unknown=int((~known).sum()),
                correct_known=int(((pred==gold)&known).sum()),
                wrong_known=int(((pred!=gold)&known&answered).sum()),
                missed=int((known&~answered).sum()),
                false_claim=int((~known&answered).sum()),correct=int((pred==gold).sum()),
                total=len(gold))
