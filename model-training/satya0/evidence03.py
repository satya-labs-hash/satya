"""Local evidence readout. Features see only the supplied text and the frozen net's scores."""
import json
import re
from pathlib import Path
import numpy as np
from cases01 import digest

# English function words and framing shared across legal reading tasks.
IGNORE=set("""an a the in on at to and be of if or by from any for all as having has is are were there
their its it do does did have that this whose who when what how why whether which under above
about here following with according apply applicable applies law text paragraph present given proposed
act action section passage language rule provision classify treated classify classified treated quoted
treat characterize characterized establish say establish conclusion position question circumstances
related words conditions fact facts instance other regard regarding shall can may should would making
case described legal status legal characterize considered issue concerning terms assign sentence
taking treat characterization this particular proper proposed specifically matter proposed within
using specified being decision fact these deciding do by under clause regard stated consider
proposal through circumstances following situation according to status as regards relevant available
determine choose alone only excerpt governing code obligation discretion such proper each his her said
stated source two does entitled request following us reader light support quotations""".split())
MODAL=set("""shall may must cannot authorized empowered obliged permitted allowed unauthorized unlawful
prohibited forbidden mandatory permissible requires authorizes forbids permits obligation compulsory
optional duty right authority entitled entitled directs instructs bans allows""".split())
NEG=set("not never no neither without unlawful illegal".split())


def root(word):
    if word.endswith("ied"):
        return word[:-3]+"y"
    if len(word)>5 and word.endswith("ies"):
        return word[:-3]+"y"
    for suff in ("izing","ation","ment","ions","ion","ally","ing","ed","es","s","e"):
        if word.endswith(suff) and len(word)-len(suff)>=3:
            word=word[:-len(suff)]
            break
    return word[:5] if len(word)>=5 else word


def countable(ws):
    return [root(s) for s in ws if s not in IGNORE and len(s)>1]


def describe(text):
    """Modality context ngrams and continuous indicators of subject/action overlap."""
    lines=re.split(r'''[.?!]["'”’)]*\s+''',text.strip())
    terms=lambda s:re.findall(r"[^\W_]+",s.casefold())
    ask=terms(lines[-1])
    body=" ".join(lines[:-1])
    quote=re.search(r'["“]([^"”]{6,})["”]',text)
    span=quote.group(1) if quote else body
    ws=terms(span)
    q=countable(ask)
    if not q:
        q=countable(terms(text.split("?")[0].rsplit(".",1)[-1]))
    bag=set(countable(ws))
    full=set(countable(terms(body)))
    hits=[v in bag for v in q]
    qset=set(q)
    body_hits=len(qset & full)
    points=[j for j,w in enumerate(ws) if w in MODAL]
    n=max(1,len(q))
    a=b=together=0
    # Only surface evidence, without looking at labels or paired prompts.
    for j in points:
        left=len(qset.intersection(countable(ws[max(0,j-14):j])))
        right=len(qset.intersection(countable(ws[j+1:j+20])))
        a=max(a,left)
        b=max(b,right)
        together=max(together,min(left,right))
    miss="".join("1" if h else "0" for h in hits)
    # Keep sentence boundaries and the direction of the predicate when checking for support.
    local=[]
    # Preserve proper-name boundaries. A surname or a company suffix can be shared.
    entities=re.findall(r"\b[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*",lines[-1])
    entities=[s for s in entities if not lines[-1].startswith(s) and s.lower() not in IGNORE]
    entity_features=[]
    for s in re.split(r"[.?!;]",quote.group(1) if quote else text[:max(0,len(text)-len(lines[-1]))]):
        terms_s=terms(s)
        for j,word in enumerate(terms_s):
            if word not in MODAL:
                continue
            pre=countable(terms_s[:j])
            post=countable(terms_s[j+1:])
            left=set(pre[-2:])
            right=set(post[:4])
            phrase=left | right
            values=set(pre+post)
            names=[set(terms(name)) for name in entities]
            subj=set(terms_s[max(0,j-4):j])
            entity_features.append([int(any(name<=subj for name in names)),
                                    int(any(name<=set(terms_s) for name in names)),
                                    int(any(name<=subj and len(name)>1 for name in names)),
                                    int(any(name<=subj for name in names) and qset<=values)])
            name_match=len(qset & left)
            verb_match=len(qset & right)
            local.append([len(qset & values)/max(1,len(qset)),len(qset & phrase)/max(1,len(qset)),
                          int(bool(left) and left<=qset),int(bool(right) and right<=qset),
                          int(name_match>0 and verb_match>0),
                          int(len(q)>1 and set(q[:2])<=left),
                          int(bool(post) and post[0] in qset),int(bool(qset) and qset<=values),
                          int(name_match>=2 and verb_match>=2),int(bool(qset) and qset<=phrase)])
    overlap=[sum(hits)/n,body_hits/max(1,len(qset)),min(5,sum(hits))/5,min(5,n-sum(hits))/5,
             min(4,body_hits)/4,min(3,a)/3,min(3,b)/3,min(2,together)/2,
             int("00" in miss),int("000" in miss),int("11" in miss),int("111" in miss),
             int(hits[0]) if hits else 0,int(hits[-1]) if hits else 0,
             int(bool(points)),int(len(points)>1),min(12,len(q))/12,min(45,len(ws))/45,
             int(any(w in NEG for w in ask)),int("?" in text)]
    # Encode constructions; the association with each label is estimated from train examples.
    signals={}
    for k,j in enumerate(points):
        term=ws[j]
        after=ws[j+1:j+4]
        pre=ws[max(0,j-16):j]
        for token in [term,
                      term+"_"+str("no" in pre),
                      "prevNo="+str("no" in pre),
                      "nextNeg="+str(bool(set(after[:1])&NEG)),
                      "nearNeg="+str(bool(set(after[:2])&NEG)),
                      "neg="+str(bool(set(after[:1])&NEG or "no" in pre)),
                      term+"_"+str(bool(set(after[:1])&NEG)),
                      term+"_"+str(bool(set(after[:2])&NEG))]:
            signals[token]=max(signals.get(token,0),1 if not k else .3)
    overlap.extend([max(a) for a in zip(*local)] if local else [0]*10)
    overlap.extend([int(bool(entities)),int(any(" " in name for name in entities)),
                    int(any(name.lower() not in body.lower() for name in entities))])
    overlap.extend([max(a) for a in zip(*entity_features)] if entity_features else [0]*4)
    # A wide lexical match cannot by itself establish disputed facts.
    overlap.extend([int(bool(set(ws)&{"if","unless","except","otherwise","when","whenever"})),
                    int(bool(set(terms(body))&{"unclear","unreported","silent","unknown","unspecified","missing","uncertain","omitted"})),
                    int(bool(set(ws)&{"may","must","shall"})),
                    sum(bool(set(terms(s))&MODAL) for s in lines[:-1])])
    return overlap,signals


def form_matrix(desc,vocabulary):
    return np.array([[row.get(t,0.) for t in vocabulary] for _,row in desc],dtype=float)


def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-50,50)))


def design(desc,raw):
    delta=np.sort(raw[:,:3],axis=1)
    margin=np.minimum((delta[:,2]-delta[:,1])/10,1.5)
    support=np.clip(raw[:,3]/8,-1.5,1.5)
    features=np.array([r for r,_ in desc])
    return np.column_stack([np.ones(len(raw)),support,margin,sigmoid(raw[:,3]),
                     features,features[:,0]*support,features[:,17]*support,features[:,17]*margin])


def combine(desc,raw,context):
    text=design(desc,np.zeros_like(raw))
    support=np.clip((text@np.array(context))/4,-2,2)
    model=design(desc,raw)
    multi=model[:,19]
    return np.column_stack([model[:,0:4],support,sigmoid(4*support),model[:,34:41],
          model[:,24:34],model[:,24:34]*model[:,21,None],
          model[:,18:22],multi*model[:,1],support*model[:,21],model[:,1]*model[:,21],
          model[:,1]*support])


def lexical(desc):
    f=np.array([row for row,_ in desc])
    return np.column_stack((np.ones(len(f)),f[:,20],f[:,20]**3,f[:,20]*f[:,2],
        f[:,20]*f[:,17],f[:,20]-f[:,0],f[:,1],f[:,15],f[:,16],f[:,17],f[:,30:]))


def apply(desc,raw,cfg):
    raw=np.asarray(raw,dtype=np.float64)
    ans=raw.copy()
    basis=combine(desc,raw,cfg["text"])@np.asarray(cfg["basis"])
    relevance=lexical(desc)@np.asarray(cfg["local"])
    basis=(basis+relevance)/2
    status=form_matrix(desc,cfg["vocab"])@np.array(cfg["status"])
    status-=status.mean(axis=1,keepdims=True)
    multi=np.array([d[0][15] for d in desc])
    # Abstain on unresolved predicates if the full neural context also lacks evidence.
    conditional=np.array([bool(d[0][-4] or d[0][-3]) for d in desc])
    basis=np.where(conditional,np.minimum(basis,raw[:,3]),basis)
    # Multiple modals can concern different parties. Retain the context-sensitive net in that case.
    ans[:,:3]+=status*(1.-multi[:,None])*cfg["weight"]
    ans[:,3]=basis
    # This readout is for a local predicate. With no clear anchor or multiple
    # operative sentences, retain the contextual decision and its stricter threshold.
    use_context=np.array([not row[14] or row[-1]>1 for row,_ in desc])
    ans[use_context]=raw[use_context]
    return ans


def thresholds(desc,cfg):
    return np.array([cfg["context_threshold"] if not f[14] or f[-1]>1 else cfg["threshold"]
                     for f,_ in desc])


def load(path):
    cfg=json.loads((path/"calibration.json").read_text())
    if cfg["model"]!=digest(path/"model.safetensors") or cfg["features"]!=digest(Path(__file__)):
        raise ValueError("Model or feature code changed since calibration")
    return cfg
