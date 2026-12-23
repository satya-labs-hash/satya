"""Inference on text only. The baseline is never selected using its test score."""
import re
from context06 import attributes,classification,condition,exception,has,concepts,certain
from roles06 import inspect,frame,keys,terms,load
from second05 import output
from corpus05 import U,B,P,D
from language05 import factneg
from route04 import fragments

def holder(t,z):
    h=z["holder"]
    m=frame(t["main"])
    if not m or not h or not keys(h):return ""
    if m[1] and m[2]<0:return ""
    if has(r"^\w+ing\b",t["main"]) and has(r'\bfor (?:each|all|every|any|the)\b',t["main"]):return ""
    if has(r"\b(?:or other|ruled that|states that)\b",h):return ""
    if h.lower() in {"it","there","they","he","she","such","this","that","them","who","which"}:return ""
    return h if h in t["text"] else ""

def prelim(t,z):
    # A new answer needs an explicit actor, matching action and clear normative phrase.
    f=frame(t["main"])
    if not (f and z["actor_same"] and z["verb"] and z["support"]>=.6 and z["overlap"]>=.62):return
    if not holder(t,z) or z["excluded"] or z["target_diff"] or t["mode"]!="none":return
    s=t["main"]
    if has(r"\b(?:unless|except|subject to|without|only|but|provided|whether|before|after|during|until|otherwise|more than|less than|at least|later than|within|prior to|upon|whenever|when|if)\b",s):return
    if t["force"]==U or t["confidence"]<.83:return
    if has(r"\b(?:is|are|may|shall|must) not\b",s) and t["force"]!=B:return
    if t["force"]==B and not has(r"\b(?:not|no|never|cannot|prohibited|forbidden|barred)\b",s):return
    return output(t["force"],"verified_subject_action",[t["index"]])

def contradicted(z,t):
    if z["support"]>.24 or not (z["verb"] or z["overlap"]>.55):return
    if z["excluded"] or z["target_diff"]:return "recipient_or_status_excluded"
    if not (holder(t,z) and z["actor_diff"]):return
    if has(r"\b(?:until|without first|with intent)\b",t["main"]):return
    if has(r"\b(?:to|whether|can|may|must|shall|decision)\b",z["actor"]):return
    h=set(keys(z["holder"]));a=set(keys(z["actor"]))
    if not h or not a or a<h:return
    if has(r'\b(?:this|that|here|it|their|who|provision|sentence|language|under|when|if|doing|procedure|law|text|passage|rule|they|those|them|someone|person|anyone)\b',z["actor"]):return
    if not (a&h) or h<a:
        return "different_subject"

def clauses(text):
    # A relative clause may follow a coordinated object. Split only if both
    # sides have an independent subject followed by their own modal.
    parts=fragments(text)
    if len(parts)>1 and any(not frame(p) or has(r'\b(?:as|that|which|who|whom|whose)\b',p[:frame(p)[0].start()]) for p in parts[1:]):
        return [text]
    return parts

def judge(c,base,model=None):
    choices=c["choices"]
    if not choices:return base
    t=choices[0]
    if len(choices)==1 and len(clauses(t["main"]))>1:
        # The earlier clause router resolves these separately. Never use one span to veto a sibling.
        return base
    if model is None:
        # Ablation. No subject or recipient inferences from the networks.
        from roles06 import comparison
        def read(t):
            z=comparison(t["main"],c["q"],"")[1]
            return dict(**z,support=.5)
    else:
        def read(t):return inspect(t["main"],c["q"],model)
    z=read(t)
    single=len(choices)==1
    if c["facts"]:
        out=attributes(c,base)
        if out:return out
        for cand in choices:
            if has(r"\b(?:except|excluding|apart from|other than)\b",cand["text"]):
                alt=exception(c,cand,read(cand))
                if alt:return alt
        if single and t["mode"]!="none":
            out=condition(t,z,c["facts"])
            if out:return out
    if single:
        alt=classification(t,z)
        if alt:return alt
    if model is None:return base
    # An identity supplied in a separate fact can license a different literal name.
    if any(i for i,s in c["facts"]):return base
    if single:
        why=contradicted(z,t)
        if why:return output(U,why)
        if base["answer"]==U:
            if c["facts"]:
                if any(factneg(s) or not certain(s) for _,s in c["facts"]):return base
                # If the question contains facts, they must actually address an initial qualification.
                prefix=t["main"].split(",")[0]
                if "," not in t["main"] or len(concepts(prefix)&concepts(c["facts"][0][1]))<2:return base
            return prelim(t,z) or base
        if not base["sources"] and holder(t,z) and z["actor_same"] and z["support"]>.6 and t["force"]==base["answer"] and z["verb"]:
            return output(t["force"],"verified_subject_citation",[t["index"]])
    elif all(t["mode"]=="none" and frame(t["main"]) and not has(r'\b(?:except|unless|otherwise|but|only|if|when|subject to|before|after)\b',t["text"]) for t in choices):
        rows=[(t,read(t)) for t in choices]
        positive=[prelim(t,z) for t,z in rows]
        hits=[p for p in positive if p]
        if len(hits)==1 and all(p or contradicted(z,t) for p,(t,z) in zip(positive,rows)):
            return hits[0]
        if all(contradicted(z,t) for t,z in rows):return output(U,"no_matching_subject")
    return base

def report(c,base,model):
    result=judge(c,base,model)
    provisions=[]
    for t in c["choices"]:
        pos=0
        for part in clauses(t["main"]):
            z=inspect(part,c["q"],model)
            h=holder(dict(t,main=part),z)
            if h and part in t["text"][pos:]:
                start=t["text"].index(part,pos)+part.index(h)
                pos=start+len(h)
                provisions.append(dict(sentence=t["index"],text=h,begin=start,end=start+len(h)))
    return dict(**result,provisions=sorted(provisions,key=lambda t:t["sentence"]))
