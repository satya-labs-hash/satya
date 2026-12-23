"""Frozen-reader extension. The model receives raw scores and text, never legal IDs or labels."""
from pathlib import Path
import re
import numpy as np
from route04 import terms,CUES
from cases01 import LABELS,digest
from check01 import read,check
from verify03 import decision
import evidence03 as evidence

# Exclude question frames and grammatical words, but keep the nouns and actions.
FUNCTION=set("""a about above according act action acts activity all an and anyone applies apply
applied applicable appropriate as ask asks assess at by been be being below but concerning
can case certain circumstance circumstances choice choose classify classified classification
code considered contain decide deciding decision determine determined did do does doing each
effect entitled establish established expressly for from following follows give gives given
governing governs has have here how if in including into is it its language law laws legal
made make manual matter no never not of on one or out paragraph paragraph party policy
position possible proposed proposes proposing proposal powers provide provides provision provisions
question record regarding regulation regulations request requests requesting restriction rule rules
ruling say says sentence should specified status statute such taking terms text than that the
their them these this those to treat treated under up was we were what whether which
whom why will wish wishes wishing want wants would with within written any anything
your you are now he she they so s person doing order notice obligations expressly strict
strictly particular regarding plan plans only contrast whereas however also put force
intends intending follows settle settled plans deciding gives matters ruling at contrast
where by effect address described proposed activity involved performance general ability
directive ordinance charter policy resolution handbook document order conditions above
manual current purpose stated individual situation other according particular""".split())
# Nouns such as record, order, notice and person can distinguish two near-identical actions.
FUNCTION-=set("notice order record person statement plan manual".split())
GRAMMAR=FUNCTION|CUES
VOCAB=sorted(CUES | set("no not never need has have is to at will by acting from discretion obligation necessary shall binding freely expressly permitted forbidden without must choose impermissible authorized unlawful legal illegal prohibited impose imposes".split()))
def stem(s):
    if len(s)>4 and s.endswith("ies"):
        return s[:-3]+"y"
    if len(s)>4 and s.endswith("ied"):
        return s[:-3]+"y"
    if len(s)>4 and s.endswith("ing"):
        s=s[:-3]
        if len(s)>2 and s[-1]==s[-2] and s[-1] in "tmnpr":
            s=s[:-1]
    elif len(s)>4 and s.endswith("ed"):
        s=s[:-2]
    elif len(s)>3 and s.endswith("s") and not s.endswith(("ss","us","is")):
        s=s[:-1]
    if len(s)>=3 and s.endswith("e"):
        s=s[:-1]
    return s

def content(words):
    # A framing word can also be the act or its object. Retain words inside an
    # infinitive phrase and apply the same representation to the document and query.
    inside=set()
    for i,w in enumerate(words[:-1]):
        if w=="to" and words[i+1] not in {"be","have","the","a","an"}:
            inside.update(range(i+1,min(i+5,len(words))))
    return [stem(w) for j,w in enumerate(words) if w not in GRAMMAR or
            (j in inside and w in {"act","action","file","record","question","order","request","decision",
                                    "apply","notice","law","agreement","contract","policy","report","rule"})]

def ratio(a,b):
    return len(a&b)/max(1,len(a))

def overlap(left,right):
    shared=left&right
    return [ratio(left,right),ratio(right,left),min(len(shared),5)/5,
            min(len(left-right),4)/4,min(len(right-left),4)/4,
            float(bool(left) and left<=right),float(bool(right) and right<=left),
            float(bool(shared))]

def inputs(question,candidates):
    question=question.strip()
    qwords=terms(question)
    q=content(qwords)
    qt=set(q)
    words=[terms(c["text"]) for c in candidates]
    # A single infinitive at the start of a coordinated sentence can be shared.
    # Restore that context only in the matching features, without changing the quotation.
    shared={}
    for j,cand in enumerate(candidates):
        prefix=re.match(r"^to\s+([^,]{1,90}),",cand["text"],re.I)
        if prefix:
            shared[cand["sentence"]]=terms(prefix[1])
        elif cand["sentence"] in shared and words[j][-1] in CUES:
            words[j]=shared[cand["sentence"]]+words[j]
    spans=[content(ws) for ws in words]
    groups=[set(s) for s in spans]
    universe=set.union(*groups)
    qseen=qt & universe
    out=[]
    for i,(cand,ws,s,w) in enumerate(zip(candidates,words,spans,groups,strict=True)):
        raw=np.asarray(cand["raw"],dtype=float)
        centered=raw[:3]-raw[:3].mean()
        net=np.clip(centered/6,-2,2).tolist()+[np.clip(raw[3]/7,-2,2)]
        competitors=set().union(*(g for j,g in enumerate(groups) if j!=i))
        local=w-competitors
        distinct=qt&(universe-w)
        scores=[len(qt&t) for t in groups]
        other=max([v for j,v in enumerate(scores) if j!=i] or [0])
        bi=lambda t:set(zip(t,t[1:]))
        qbi=bi(q)
        focus=[j for j,x in enumerate(ws) if x in CUES]
        k=focus[0] if focus else len(ws)
        before=set(content(ws[:k])[-3:])
        after=set(content(ws[k+1:])[:4])
        left=overlap(w,qt)+overlap(w,qseen)+overlap(local,qt)+overlap(bi(s),qbi)
        left+=overlap(before,qt)+overlap(after,qt)
        left+= [min(len(distinct),4)/4,int(bool(distinct)),min(len(qt-universe),4)/4,
                np.clip((scores[i]-other)/3,-1,1),int(scores[i]==max(scores)),
                int(scores[i]>other),int(bool(w) and w<=qt),
                int(bool(qt) and qt<=w),min(len(qt),10)/10,min(len(s),12)/12,
                int(bool(s) and s[0] in qt),int(bool(s) and s[-1] in qt),
                int(bool(q) and q[0] in w),int(bool(q) and q[-1] in w),
                int(bool(focus)),min(len(ws),40)/40,
                int(bool(before&qt) and bool(after&qt)),min(len(w&qt),10)/10]
        # Words present in the question in the source spelling, before any stemming.
        lhs=set(ws)-GRAMMAR
        rhs=set(qwords)-GRAMMAR
        left+=overlap(lhs,rhs)
        seq=lambda ws:set(zip(ws,ws[1:],ws[2:]))
        intersection=seq(qwords)&seq(ws)
        elsewhere=set().union(*(seq(xx) for j,xx in enumerate(words) if j!=i))
        left+=overlap(seq(ws),seq(qwords))+[min(len((seq(qwords)&elsewhere)-intersection),4)/4]
        left+=overlap({v[:5] for v in w},{v[:5] for v in qt})
        # The legal force of cue words, negation and their combinations is learned.
        unique=set(ws)
        neg=set("no not never neither".split())
        near=any(any(x in neg for x in ws[j+1:j+4]) for j in focus)
        syntax=[int(t in unique) for t in VOCAB]+[int(near),int("no" in ws[:k]),int(bool(neg&unique)),
                int(bool(set(ws[k+1:k+2])&neg)),int(bool(set(ws[:k])&neg)),
                int("has to" in " ".join(ws)),int("is to" in " ".join(ws))]
        out.append((left+[net[-1],max(net[:3]),min(net[:3])],syntax+net[:3]))
    return out

def forward(x,weights):
    a,b,c,d=weights
    return np.tanh(x@a+b)@c+d

def parameters(arrays):
    return [[arrays[f"{head}{i}"] for i in range(4)] for head in ("scope","force")]

def local_scores(packed,params):
    xs,xm=packed
    yes=forward(xs,params[0])[:,0]
    status=forward(xm,params[1])
    p=np.exp(status-status.max(axis=1,keepdims=True))
    p/=p.sum(axis=1,keepdims=True)
    return np.column_stack([1/(1+np.exp(-np.clip(yes,-60,60))),p])

def corroborated(scores,threshold,previous):
    # Retain a confident whole-document decision only if a unique clause agrees.
    # This can restore an answer, but never turn a prior abstention into a decision.
    candidate=scores[:,0]>=min(.15,threshold)
    force=scores[:,1:]
    if (previous in LABELS[:3] and candidate.sum()==1 and
        force[candidate, LABELS.index(previous)][0]>=.95):
        return np.flatnonzero(candidate)
    return np.array([],dtype=int)


def resolve(scores,threshold,previous):
    """Combine only equally ranked clauses. No priority between competing rules is inferred."""
    hit=np.flatnonzero(scores[:,0]>=threshold)
    if not len(hit):
        agreed=corroborated(scores,threshold,previous)
        if len(agreed):
            return previous,agreed.tolist(),"whole_and_clause_agree"
        return "unknown",[],"no_matching_provision"
    # A second plausible, contrary rule must not disappear just because it
    # missed the stricter threshold for issuing a positive decision alone.
    hit=np.flatnonzero(scores[:,0]>=min(.35,threshold))
    accepted=scores[hit,1:]
    if np.min(accepted.max(axis=1))<.60:
        return "unknown",hit.tolist(),"unclear_wording"
    types=set(accepted.argmax(axis=1).tolist())
    if len(types)!=1:
        return "unknown",hit.tolist(),"different_directions"
    return LABELS[types.pop()],hit.tolist(),"aligned"

def original(items,cfg):
    prompts=[r["passage"]+" "+r["question"] for r in items]
    desc=[evidence.describe(p) for p in prompts]
    raw=evidence.apply(desc,[i["raw"] for i in items],cfg)
    levels=evidence.thresholds(desc,cfg)
    return [decision(a.tolist(),t)[0] for a,t in zip(raw,levels,strict=True)]

def decision_rows(rows,params,level,base):
    data=[]
    for r in rows:
        if r["route"]=="binding":
            data.extend(inputs(r["question"],r["clauses"]))
    if data:
        scores=local_scores([np.array(a,dtype=np.float64) for a in zip(*data)],params)
    result=[]
    j=0
    for r,old in zip(rows,base,strict=True):
        if r["route"]!="binding":
            result.append(dict(prediction=old,chosen=[],reason=r["route"],scores=[]))
            continue
        stop=j+len(r["clauses"])
        each=scores[j:stop]
        answer,indices,reason=resolve(each,level,old)
        result.append(dict(prediction=answer,chosen=indices,reason=reason,scores=each.tolist()))
        j=stop
    return result

def load(root):
    folder=root/"satya04"
    meta=read(folder/"selected.json")
    for name,sha in meta["files"].items():
        check(digest(root/name)==sha,"Model mismatch "+name)
    for name,sha in meta["code"].items():
        check(digest(Path(__file__).with_name(name))==sha,"Reader mismatch "+name)
    params=parameters(np.load(folder/"binding.npz",allow_pickle=False))
    return params,meta["threshold"],evidence.load(root/"satya03c")
