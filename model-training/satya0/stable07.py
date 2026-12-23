"""Shape-stable MLX inference, preserving the frozen reader's single-input contract.

Tokenization can share a batch, but the GPU sees each question at its own unpadded
length. Local clauses from one question keep the grouping, deduplication and order
of the legacy single-input reader. Never pool clauses across unrelated questions.
"""
from collections import deque

import mlx.core as mx
import numpy as np

from extract04 import load
from route04 import analyze, local_text
from scope03 import vectors
from stage01 import answer_ids


def _groups(items):
    for row in items:
        p,q=row["passage"],row["question"]
        _,clauses,row["route"]=analyze(p,q)
        row["clauses"]=[dict(sentence=i,text=s) for i,s in clauses]
        yield [p+" "+q],[row]
        if row["route"]=="binding":
            yield [local_text(part["text"],q) for part in row["clauses"]],row["clauses"]


def _commit(pending):
    result,positions,targets=pending.popleft()
    values=np.asarray(result)
    if not np.isfinite(values).all():
        raise ValueError("Invalid model output")
    for i,target in zip(positions,targets,strict=True):
        target["raw"]=values[i].tolist()


def extract(net,t,items):
    """Mutate and return text-only rows. Signatures and embeddings follow extract04."""
    if not items:
        return items
    net.eval()
    choices=answer_ids(t)[:3]
    pending=deque()
    # The old path evaluates at most 8 local clauses per question. The public
    # batch may be much larger. Bound token and pending GPU memory independently.
    for start in range(0,len(items),128):
        groups=list(_groups(items[start:start+128]))
        prompts=list(dict.fromkeys(s for group,_ in groups for s in group))
        ids,pos=vectors(prompts,t)
        index={s:i for i,s in enumerate(prompts)}
        for group,targets in groups:
            unique=sorted(dict.fromkeys(group),key=len)
            rows=[index[s] for s in unique]
            end=int(pos[rows].max())+1
            x=mx.array(ids[rows,:end])
            y=net.heads(x,mx.array(pos[rows]),choices)
            mx.async_eval(y)
            order={s:i for i,s in enumerate(unique)}
            pending.append((y,[order[s] for s in group],targets))
            if len(pending)>=4:
                _commit(pending)
    while pending:
        _commit(pending)
    return items
