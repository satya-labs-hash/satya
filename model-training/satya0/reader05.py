"""Read the supplied text only. 0.4 remains an immutable path for uncovered inputs."""
import json,re
from pathlib import Path
import numpy as np
from binding04 import forward,load as base_load,decision_rows,original
from language05 import (context,cw,terms,RULE,UNSURE,force_features,align_features,
                        fact_features,fact_terms,factneg)
from cases01 import LABELS,digest
from check01 import check
from corpus05 import U,P,B,D

def load05(root):
    f=root/"satya05"
    info=json.loads((f/"training.json").read_text())
    check(info["sha"]==digest(f/"language.npz"),"New parameters changed")
    for name,h in info["sources"].items():
        check(h==digest(Path(__file__).with_name(name)),name+" changed")
    with np.load(f/"language.npz",allow_pickle=False) as a:
        return {k:[a[k+str(i)] for i in range(4)] for k in info["runs"]}

def prob(feats,params):
    x=forward(np.asarray(feats,dtype=float),params)
    p=np.exp(x-x.max())
    return p/p.sum()

def status(params,t,facts):
    if t["mode"]=="none":
        return "plain",[]
    matches=[]
    cond=t["cond"]
    for idx,f in facts:
        rel=prob(fact_features(cond,f),params["relation"])
        common=fact_terms(cond)&fact_terms(f)
        minimal=fact_terms(cond)-{"show","say","state","read"}
        if UNSURE.search(f) or not common:
            continue
        relation=int(rel.argmax()) if max(rel)>=.72 else 2
        if minimal and minimal<=common and relation==2:
            relation=int(factneg(cond)!=factneg(f))
        if relation!=2:
            matches.append((relation,idx))
    if not matches:
        return "missing",[]
    if len(set(a for a,_ in matches))>1:
        return "conflict",[]
    return ("met" if matches[0][0]==0 else "failed"),[i for _,i in matches if i]

def score(params,passage,question,prev):
    q,s,rules,facts=context(passage,question)
    out=[]
    for t in rules:
        af=align_features(t["main"],q,[z["main"] for z in rules if z!=t],[v for _,v in facts])
        align=float(prob(af,params["scope"])[1])
        force=prob(force_features(t["main"]),params["force"])
        label=LABELS[int(force.argmax())]
        state,proof=status(params,t,facts)
        # A condition going unmet is not, by itself, an opposite rule.
        answer=label
        if state!="plain":
            if state in ("missing","conflict"):
                answer=U
            elif t["mode"]=="only" and state=="failed":
                answer=B if label in (P,D) else U
            elif (t["mode"]=="unless")!=(state=="failed"):
                answer=U
        out.append(dict(**t,match=align,force=label,confidence=float(force.max()),state=state,alternative=alternative(params,t,facts),
                        evidence=sorted(set([t["index"]]+proof)),answer=answer))
    return dict(q=q,sentences=s,facts=facts,choices=sorted(out,key=lambda c:-c["match"]),old=prev)

def prepare(root,rows):
    reader=base_load(root)
    params=load05(root)
    old=original(rows,reader[2])
    if all("previous" in r for r in rows):
        check(old==[r["previous"] for r in rows],"Changed 0.3 answers")
    predictions=decision_rows(rows,*reader[:2],old)
    result=[]
    for i,(r,p) in enumerate(zip(rows,predictions,strict=True)):
        ref=sorted({r["clauses"][j]["sentence"] for j in p["chosen"]})
        divisions=[t["sentence"] for t in r["clauses"]]
        ranking=sorted(zip(divisions,p["scores"]),key=lambda z:-z[1][0])
        prev=dict(v3=old[i],v4=p["prediction"],refs=ref,reason=p["reason"],route=r["route"],
                  best=ranking[0][0] if ranking else None,coordinated=len(divisions)!=len(set(divisions)))
        result.append(score(params,r["passage"],r["question"],prev))
    return result

def contextual_actor(c):
    # A fact can identify which of two roles is involved even if the
    # question itself repeats words from the other provision.
    choices=c["choices"]
    if len(choices)<2:
        return None
    facts=[(k,f) for k,f in c["facts"] if k and re.search(
        r"\b(?:(?:is|was) (?:an? |in |at |the )|identif\w* .* as |belongs? to |classif\w* .* as )",f,re.I)]
    hits=[]
    for k,f in facts:
        if UNSURE.search(f) or factneg(f):
            continue
        for t in choices:
            specific=set(cw(t["main"]))-set().union(*(set(cw(v["main"])) for v in choices if v!=t))
            overlap=set(cw(f))&specific
            if overlap and len(set(cw(f))&set(cw(t["main"])))>=2 and t["mode"]=="none":
                hits.append((t,k))
    if len(hits)==1:
        t,k=hits[0]
        if set(cw(t["main"]))&set(cw(c["q"])) and t["confidence"]>=.80:
            return t,k

def alternative(params,t,facts):
    """A stated exception may supply another outcome. An exception alone does not."""
    split=re.split(r'\b(?:except that|except for|except|unless|but if|however,?)\s+',t["text"],maxsplit=1,flags=re.I)
    if len(split)!=2 or not RULE.search(split[0]) or not RULE.search(split[1]):
        return None
    special=split[1]
    restriction=special[:RULE.search(special).start()]
    if not fact_terms(restriction):
        return None
    support=[k for k,f in facts if not (factneg(f) or UNSURE.search(f))
             and fact_terms(restriction)-fact_terms(split[0])
             and (fact_terms(restriction)-fact_terms(split[0])-{"who","alone","other","also","where"})<=fact_terms(f)]
    if not support:
        return None
    if re.search(r"\b(?:stay|keep|remain|leave|exclude|avoid|refrain|cease|omit)\b",special,re.I):
        return None  # The question may ask for the opposite of this action.
    scores=prob(force_features(special),params["force"])
    if max(scores)<.9:
        return None
    label=LABELS[int(scores.argmax())]
    return dict(answer=label,sources=sorted({t["index"],*filter(bool,support)}) if label!=U else [],
                reason="explicit_exception")

def choose(c,level=.85,force_level=.80):
    v=c["old"]
    q=c["q"]
    choices=c["choices"]
    def reply(answer,refs,reason):
        return dict(answer=answer,sources=sorted(set(refs)) if answer!=U else [],reason=reason)
    def prior():
        return reply(v["v4"],v["refs"],"prior_"+v["reason"])
    if not choices or len(choices)>8 or v["reason"]=="different_directions":
        return prior()
    a=choices[0]
    b=choices[1]["match"] if len(choices)>1 else 0
    distinct=a["match"]-b>.16
    strong=a["match"]>=level and a["confidence"]>=force_level and distinct
    long=max(len(terms(t["text"])) for t in choices)>=18
    inq=[f for k,f in c["facts"] if not k]
    explicit=any(t["mode"]!="none" for t in choices)
    complex_context=any(re.search(r"\b(?:priority|overrides?|supersedes?|prevails?|controlling|precedence)\b",s,re.I)
                        for s in c["sentences"])
    if complex_context or (v["coordinated"] and not long) or any('"' in s or '“' in s for s in c["sentences"]):
        return prior()
    if v["coordinated"] and any(re.search(r"\b(?:but|while|whereas|and)\b",s,re.I)
                               and len(RULE.findall(s))>1 for s in c["sentences"]):
        return prior()
    if len(choices)==1 and a.get("alternative") and set(cw(a["text"]))&set(cw(q)):
        return a["alternative"]
    if re.search(r"\b(?:except (?!if|when|where)|other than|but if|however,|where\b.+\b(?:must|shall|banned))",a["text"],re.I) and not long:
        return prior()
    if any(UNSURE.search(f) for _,f in c["facts"]) and (a["mode"]!="none" or long):
        return reply(U,[],"unresolved_fact")
    subject=contextual_actor(c)
    if subject:
        t,k=subject
        if t["answer"]!=U:
            return reply(t["answer"],[k,t["index"]],"actor_from_fact")
    if explicit and a["mode"]!="none" and distinct:
        # Compound predicates require the complete reading. Never treat a
        # failed surface match as proof that an exception applies.
        if a["state"]=="missing" and c["facts"] and (long or len(choices)>1):
            if v["route"] in ("conditional_facts","additional_facts") and any(
                    re.search(r'\b(?:fewer|more than|less than|exceeds?|at least|at most|before|after|above|below)\b',
                              t["text"],re.I) for t in choices):
                return prior()
            if (not strong and v["v4"]==a["force"] and len(choices)>1) or (a["mode"]!="only" and len(terms(a["cond"]))>8):
                return prior()
        if a["state"]=="failed" and a["mode"]=="if" and len(terms(a["cond"]))>15 and len(inq)>1:
            return prior() if v["v4"]==a["force"] else reply(U,[],"compound_premise")
        if a["state"] in ("missing","conflict") or a["answer"]==U:
            return reply(U,[],"condition_"+a["state"])
        if strong or (a["mode"]=="only" and a["state"]=="failed" and a["match"]>=.5
                      and a["confidence"]>.96 and v["best"]==a["index"] and b<.1):
            return reply(a["answer"],a["evidence"],"condition_"+a["state"])
        return reply(U,[],"uncertain_condition_scope")
    if a["force"]==U and a["confidence"]>.80 and distinct:
        return reply(U,[],"no_affirmative_basis")
    mismatch=any(word.startswith("non") and word[3:] in terms(a["main"]) for word in terms(q))
    if mismatch:
        return reply(U,[],"excluded_modifier")
    if (v["best"]==a["index"] and a["state"]=="plain" and a["match"]-b>.10 and a["confidence"]>=.95
        and len(set(cw(a["main"])) & set(cw(q)))>=3 and long and
        ((a["force"]==v["v3"] and v["v4"]==U and a["match"]>.12) or
         (v["v4"]!=U and a["force"]==B and re.search(r'\b(?:nothing|never|no person|no one)\b',a["main"],re.I)))):
        return reply(a["force"],a["evidence"],"independent_agreement")
    if strong and a["confidence"]>.98 and a["mode"]=="none" and re.search(
            r'\b(?:never|mandated|strictly|without delay|unlawful)\b',a["main"],re.I):
        if set(cw(q))<=set(cw(a["main"])) and len(set(cw(q)))>=2:
            return reply(a["answer"],a["evidence"],"explicit_modality")
    if (long or inq) and strong and a["answer"]!=U and (v["v4"] in (U,a["answer"]) or
                (a["confidence"]>.99 and a["force"]==B)):
        return reply(a["answer"],a["evidence"],"language")
    if v["v4"]==U and v["v3"]!=U and v["reason"]=="no_matching_provision":
        # Retain a previously supported answer when its action can be
        # identified in a single clause, even if the question is elliptical.
        matching=[t for t in choices if t["answer"]==v["v3"] and t["confidence"]>.65
                  and len(choices)==2 and not long and
                  (len(set(cw(choices[0]["main"]))&set(cw(choices[1]["main"])))>=2 or
                   len({j["force"] for j in choices})==1)]
        overlap=[(len(set(cw(t["main"]))&set(cw(q))),t) for t in matching]
        overlap.sort(key=lambda z:-z[0])
        if overlap and overlap[0][0]>=3 and (len(overlap)==1 or overlap[0][0]>overlap[1][0]):
            t=overlap[0][1]
            missing=set(cw(q))-set(cw(t["main"]))
            if (not missing or (len(missing)==1 and (re.search(r'\b(?:same|also|likewise)\b',t["text"],re.I)
                            and missing<=set().union(*(set(cw(j["main"])) for j in choices))))):
                return reply(t["answer"],t["evidence"],"confirmed_previous")
    if v["v4"]==U and len(choices)==1 and strong and a["answer"]!=U:
        covered=set(cw(q))<=set(cw(a["main"]))
        if covered and len(set(cw(a["main"]))&set(cw(q)))>=2 and not re.search(r'\b(?:except|other than|subject to)\b',a['text'],re.I):
            return reply(a["answer"],a["evidence"],"single_supported")
    if v["v4"]!=U and not v["refs"] and strong and a["answer"]==v["v4"]:
        return reply(a["answer"],a["evidence"],"confirmed_reference")
    return prior()
