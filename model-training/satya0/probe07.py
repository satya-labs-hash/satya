"""Audit legacy batch geometry and per-request reproducibility using pre-0.7 inputs only."""
import csv
import json
import random
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import mlx.core as mx
import numpy as np

import evidence03
import extract04
import scope03
import stable07
from cases01 import digest
from check01 import check
from stage01 import answer_ids
from verify03 import decision


def describe(prompt,raw,cfg):
    features=[evidence03.describe(prompt)]
    threshold=float(evidence03.thresholds(features,cfg)[0])
    adjusted=evidence03.apply(features,[raw],cfg)[0].tolist()
    label,score=decision(adjusted,threshold)
    return dict(raw=raw,adjusted=adjusted,threshold=threshold,strength=score,base=label)


def prompt(row):
    return row["passage"]+" "+row["question"]


def input_only(rows):
    return [dict(passage=t["passage"],question=t["question"]) for t in rows]


def vectors_for_control(t,text,width,padded):
    ids,pos=scope03.vectors([text],t)
    assert ids.shape[1]<=padded<=256
    # All copies are identical. Added right padding comes strictly after the output token.
    x=np.pad(ids,((0,0),(0,padded-ids.shape[1])))
    return mx.array(np.repeat(x,width,axis=0)),mx.array(np.repeat(pos,width))


def score_shape(net,t,text,width,padded):
    ids,positions=vectors_for_control(t,text,width,padded)
    return net.heads(ids,positions,answer_ids(t)[:3])[0].tolist()


def observed_layers(net,ids,length):
    """Trace unpadded prefix only. Match model.Block and scope03.representations."""
    marks=mx.concatenate([mx.zeros_like(net.marker)[None,:],net.marker[None,:],
                          net.repeated[None,:],net.query_marks],axis=0)
    x=net.embedding[ids%net.vocab]+marks[ids//net.vocab]
    yield "embedding",x[0,:length]
    for i,b in enumerate(net.blocks):
        batch,n,width=x.shape
        def rotate(y):
            return mx.fast.rope(y,b.dim,traditional=False,base=10000,scale=1.0,offset=0)
        names="block"+str(i+1)+"."
        norm=b.pre_attention(x)
        yield names+"rms",norm[0,:length]
        qkv=b.qkv(norm.astype(mx.bfloat16))
        yield names+"qkv",qkv[0,:length]
        packed=qkv.reshape(batch,n,3,b.heads,b.dim)
        q,k,v=(packed[:,:,j].transpose(0,2,1,3) for j in range(3))
        q,k=rotate(q),rotate(k)
        yield names+"rope_q",q[0,:,:length]
        yield names+"rope_k",k[0,:,:length]
        attention=mx.fast.scaled_dot_product_attention(q,k,v,scale=b.dim**-.5,mask="causal")
        yield names+"attention",attention[0,:,:length]
        x=x+b.out(attention.transpose(0,2,1,3).reshape(batch,n,width))
        yield names+"attended",x[0,:length]
        gate,up=mx.split(b.gate_up(b.pre_feedforward(x).astype(mx.bfloat16)),2,axis=-1)
        x=x+b.down(scope03.nn.silu(gate)*up)
        yield names+"ffn",x[0,:length]


def first_change(net,t,text,width,padded):
    length=scope03.vectors([text],t)[0].shape[1]
    a,_=vectors_for_control(t,text,1,length)
    b,_=vectors_for_control(t,text,width,padded)
    for (k,u),(l,v) in zip(observed_layers(net,a,length),observed_layers(net,b,length),strict=True):
        check(k==l,"Trace order")
        diff=mx.abs(u.astype(mx.float32)-v.astype(mx.float32))
        mx.eval(diff)
        delta=float(mx.max(diff).item())
        if delta:
            return dict(first=k,max_delta=delta,count=int(mx.sum(diff!=0).item()),elements=int(diff.size))
    return dict(first=None)


def controlled(net,t,cfg,rows,a,b):
    # Reconstruct sorting, co-batching and padding of the unmodified historical reader.
    ordered=sorted(dict.fromkeys(prompt(r) for r in rows),key=len)
    text=prompt(a)
    index=ordered.index(text)
    start=index//32*32
    batch=ordered[start:start+32]
    enc,pos=scope03.vectors(batch,t)
    width=len(batch)
    padded=min(enc.shape[1],((int(pos.max())+16)//16)*16)
    length=int(pos[index-start])+1
    check(a["raw"]==score_shape(net,t,text,1,length),"Single raw scores changed")
    full=scope03.predict(net,(enc,pos),t)[index-start].tolist()
    check(b["raw"]==full,"Legacy batch raw scores changed")
    check(scope03.vectors([text],t)[0][0].tolist()==enc[index-start,:length].tolist(),"Token drift")
    controls=[]
    for w in sorted({1,2,8,width}):
        for n in sorted({length,padded}):
            raw=score_shape(net,t,text,w,n)
            controls.append(dict(width=w,columns=n,delta_from_single=max(abs(x-y) for x,y in zip(raw,a["raw"])),
                            **describe(text,raw,cfg)))
    return dict(question=a["question"],tokens=length,legacy_width=width,legacy_columns=padded,
                position=index-start,single=describe(text,a["raw"],cfg),batch=describe(text,b["raw"],cfg),
                controls=controls,first_width_change=first_change(net,t,text,width,length),
                first_padding_change=first_change(net,t,text,1,padded),
                first_combined_change=first_change(net,t,text,width,padded))


def audit(root):
    dst=root/"satya07/numeric"
    dst.mkdir(parents=True,exist_ok=True)
    single=root/"satya06c/single-raw.jsonl"
    old=root/"satya06/relative-raw.jsonl"
    historic=[json.loads(line) for line in old.read_text().splitlines()]
    ref=[json.loads(line) for line in single.read_text().splitlines()]
    rows={prompt(row):row for row in ref}
    with (root/"satya06c/individual-independent.tsv").open(encoding="utf-8-sig") as f:
        relevant={r["问题"] for r in csv.DictReader(f,delimiter="\t") if r["编号"]=="relative6-05"}
    check(len(historic)==42 and len(ref)==len(rows)==627 and len(relevant)==2,"Historical input missing")
    net,t=stable07.load(root)
    cfg=evidence03.load(root/"satya03c")
    focus=[controlled(net,t,cfg,historic,rows[prompt(r)],r) for r in historic if r["question"] in relevant]
    check(len(focus)==2,"Both question variants required")
    for z in focus:
        print(z["question"],z["first_width_change"],z["first_padding_change"],z["first_combined_change"])
        print("actual:",z["single"]["strength"],z["batch"]["strength"])
        print("copies:",[(x["width"],x["columns"],round(x["strength"],8)) for x in z["controls"]],flush=True)
    (dst/"geometry.json").write_text(json.dumps(focus,indent=2))
    order=list(range(len(ref)))
    shuffled=order[:]
    random.Random(729).shuffle(shuffled)
    duplicate_order=shuffled+[i for i,r in enumerate(ref) if r["question"] in relevant]+shuffled[:10]
    modes=[("original",1,order),("reversed",2,order[::-1]),("permuted",7,shuffled),
           ("original",16,order),("permuted",32,shuffled),("original",128,order),
           ("duplicates",len(duplicate_order),duplicate_order)]
    cases=[]
    for mode,size,ix in modes:
        start=time.perf_counter()
        result=[]
        for j in range(0,len(ix),size):
            chunk=input_only(ref[i] for i in ix[j:j+size])
            result.extend(stable07.extract(net,t,chunk))
        elapsed=time.perf_counter()-start
        check(len(result)==len(ix),"Wrong number of answers")
        bad=sum(r!=ref[i] for r,i in zip(result,ix,strict=True))
        cases.append(dict(order=mode,width=size,n=len(ix),raw_mismatched=bad,seconds=elapsed))
        print(cases[-1],flush=True)
        check(not bad,"Stable inputs changed")
    # Verify boundaries. The synthetic long input must not be silently truncated.
    check(stable07.extract(net,t,[])==[],"Expected empty list")
    for p,q in [("","What?"),("The court may issue an order. ",""),("The court shall decide. "*420,"What?")]:
        try: stable07.extract(net,t,[dict(passage=p,question=q)])
        except ValueError:pass
        else:raise RuntimeError("Invalid input accepted")
    # Repeated timings on same warm net, balanced order. No comparison depends on a fast machine.
    speeds={}
    for k in range(4):
        for name,fn in ([("stable",stable07.extract),("legacy_batch",extract04.extract)] if k%2==0 else
                        [("legacy_batch",extract04.extract),("stable",stable07.extract)]):
            data=input_only(ref)
            start=time.perf_counter()
            fn(net,t,data)
            elapsed=time.perf_counter()-start
            speeds.setdefault(name,[]).append(elapsed)
            if name=="stable":check(data==ref,"Repeated-run drift")
    medians={k:statistics.median(v) for k,v in speeds.items()}
    report=dict(reference_sha=digest(single),historic_sha=digest(old),stable_sha=digest(Path(stable07.__file__)),
        probe_sha=digest(Path(__file__)),geometry_sha=digest(dst/"geometry.json"),runtime=str(mx.default_device()),
        input_count=len(ref),clauses=sum(len(r["clauses"]) for r in ref if r["route"]=="binding"),
        routes=Counter(r["route"] for r in ref),widths=cases,checks=sum(v["n"] for v in cases),
        seconds=speeds,median_seconds=medians,stable_over_legacy=medians["stable"]/medians["legacy_batch"])
    (dst/"parity.json").write_text(json.dumps(report,indent=2))
    print("Median seconds:",medians,"ratio",report["stable_over_legacy"])


if __name__=="__main__":
    audit(Path(sys.argv[1]))
