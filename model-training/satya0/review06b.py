"""Second pass using the same sealed neural parameters with revised context and role checks."""
import re
from roles06 import inspect,keys,frame,focus
from reader06 import report,prelim,holder,clauses
from context06 import has,concepts
from evidence06b import identity,location,property_match,joint,special_conditions
from second05 import output
from corpus05 import U,D,P,B

def refocus(q):
    # A predicate adverb is not part of the job title.
    return re.sub(r"\b(?:further|also|already|again|jointly|separately|personally|lawfully|directly|immediately)\s+(?=\w+ing\b)","",
           re.sub(r"\bwhat is the (?:rule|position|policy|standard) (?:for|on)\s+","What follows about ",q,flags=re.I),flags=re.I)

def branches(t,z):
    # Shared subject: split at the second modal and require a unique matching object.
    clauses=re.split(r',?\s+but\s+(?=(?:must|shall|may)\b)',t["main"],flags=re.I)
    if len(clauses)!=2 or not z["actor_same"] or not z["verb"]:return
    if has(r"\b(?:if|unless|before|during|after|subject to|only|except)\b",t["main"]):return
    before,after=clauses
    left=frame(before);right=frame(after)
    if not left or not right:return
    want=z["action"]
    def score(s,m):
        pred=s[m[0].end():]
        pred=re.sub(r"^\s*(?:not|never)\s+","",pred,flags=re.I)
        if not keys(pred) or not keys(want) or keys(pred)[0]!=keys(want)[0]:return set()
        return concepts(re.split(r'\bto\b',pred,flags=re.I)[-1])
    sides=score(before,left),score(after,right)
    if not all(sides):return
    # Avoid taking a negated relative clause as the requested beneficiary.
    target=re.split(r"\b(?:who|that|which) (?:is|are) not\b",want,1,flags=re.I)[0]
    target=concepts(re.split(r"\bto\b",target,flags=re.I)[-1])
    distinct=[(a-b-{"other","such"})&target for a,b in (sides,sides[::-1])]
    if bool(distinct[0])==bool(distinct[1]):return
    selected,m=(before,left) if distinct[0] else (after,right)
    if m[0][0].lower() not in ("may","shall","must"):return
    neg=has(r"^\s*not\s+",selected[m[0].end():])
    if neg and has(r"^\s*not (?:be required|have to|be obligated)",selected[m[0].end():]):return
    return output(B if neg else P if m[0][0].lower()=="may" else D,"coordinated_object",[t["index"]])

def aligned(t,z):
    s=t["main"];a=z["actor"];h=z["holder"]
    if not holder(t,z) or not a:return
    if len(clauses(s))>1 or not (z["verb"] or z["overlap"]>=.6):return
    # Keep a title when a past-participle modifier is explicitly predicated of that title.
    if set(keys(h))<set(keys(a)):
        extra=set(keys(a))-set(keys(h))
        if has(r'\b\w+ed\b',a) and extra<=set(keys(s)) and not has(r'\b(?:not|other|different|former|outside)\b',a):
            if extra<=set(keys(s.split(h,1)[-1].split(" by ",1)[0])):
                return "compatible"
    if z["support"]>=.1 or not z["actor_diff"] or z["overlap"]<.55:return
    if has(r'\b(?:it|that|how|what|decision|to|whether|must|this|if|when|with|law|provision|rule|text|we|they)\b',re.split(r'\bwho\b',a,flags=re.I)[0]):return
    if has(r"\b(?:other|different|another|outside|instead|independent)\b",a):
        if has(r"\b(?:another|other|different)\b",s) and set(keys(h))<=set(keys(a)):return
        return "mismatch"
    # Compare heads and institutional qualifiers separately. Shared parentage alone is insufficient.
    head=lambda x:set(keys(re.split(r"\b(?:of|who|that|for|under|in)\b",x,1,flags=re.I)[0]))
    th,qa=head(h),head(a)
    if not th or not qa:return
    if has(r'\b(?:and|or)\b',h) and th&qa:return
    if th.isdisjoint(qa) and has(r"\b(?:of|who|that)\b",a) and z["overlap"]>=.7:
        return "mismatch"
    if th==qa and " of " in h.lower() and " of " in a.lower() and set(keys(a))-set(keys(h)) and set(keys(h))-set(keys(a)):
        return "mismatch"

def bound(t,q,model):
    s=t["main"]
    z=inspect(s,q,model)
    h=z["holder"]
    # A job title may itself start with an -ing word. Keep an exact title
    # intact when the action following it occurs in the predicate.
    if h and not keys(z["actor"]) and focus(q).lower().startswith(h.lower()+" "):
        rest=focus(q)[len(h):].strip()
        if has(r"^\w+ing\b",rest) and frame(s) and keys(rest) and keys(rest)[0] in keys(s[frame(s)[0].end():]):
            z=dict(z,actor=h,action=rest,actor_same=True,actor_diff=False,verb=True)
    return z

def refine(c,base,prior,model):
    if not c["choices"]:return prior
    q=refocus(c["q"])
    pairs=[(t,bound(t,q,model)) for t in c["choices"]]
    if c["facts"]:
        loc=location(c,pairs)
        if loc:return loc
        if any(i for i,_ in c["facts"]):
            proof=identity(c,pairs) or property_match(c,pairs)
            if proof:return proof
    t,z=pairs[0]
    if len(pairs)==1:
        if t["mode"]!="none" and c["facts"]:
            proof=special_conditions(t,z,c["facts"]) or joint(t,z,c["facts"])
            if proof:return proof
        rel=aligned(t,z)
        if rel=="mismatch":return output(U,"changed_institution_or_position")
        if prior["reason"]=="different_subject" and (rel=="compatible" or z["actor_same"] and z["support"]>.6):
            return base
        if t["mode"]=="if" and has(r",\s*where (?:appropriate|practicable|applicable),",t["text"]):
            full=inspect(t["text"],q,model)
            if (full["actor_same"] and full["verb"] and full["support"]>.65 and full["overlap"]>.9
                    and not has(r"\b(?:if|when|before|after|unless)\b",t["text"]) and t["force"]==P):
                return output(t["force"],"incidental_qualifier",[t["index"]])
    for t,z in pairs:
        split=branches(t,z)
        if split:return split
    return prior

def predict(c,base,model):
    prev=report(c,base,model)
    new=refine(c,base,prev,model)
    return dict(**{k:new[k] for k in ("answer","sources","reason")},provisions=prev["provisions"])
