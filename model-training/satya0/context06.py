"""Explicit checks for composite facts, disjunctions, changed objects and exceptions."""
import re
from language05 import UNSURE, factneg, fact_terms
from roles06 import keys,norm,terms
from second05 import output
from corpus05 import U,B

def has(pattern,s):
    return bool(re.search(pattern,s,re.I))
def certain(s):
    return not (UNSURE.search(s) or has(r"\b(?:might|tomorrow|will|future|possibly|another|different|would|could|not yet|unverified|other than)\b",s))
def concepts(s):
    return {norm(w) for w in terms(s) if len(w)>1 and w not in
           set("no not both neither nor also either the this such that his her him its she he an is are by there and or being been has have to of on in was were as fact it they at do does did only each all any with be for from same said".split())}
def agreed(t,indices,why):
    return output(t["force"],why,[t["index"],*indices])

def two(cond,facts,t):
    # Distinct witnesses plus explicit closure. Repeating one statement cannot count twice.
    need=concepts(cond)
    names={};closed=[]
    if len(need)<2:return
    for i,s in facts:
        given=concepts(s)
        if not need&given:continue
        if not certain(s) or factneg(s):
            return output(U,"unverified_pair")
        if has(r"\b(?:only two|only 2|exactly two|two in total)\b",s):
            closed.append(i)
        elif need<=given:
            who=given-need
            if len(who)==1:names[next(iter(who))]=i
    if len(names)==2 and closed:
        return agreed(t,[*names.values(),closed[0]],"two_distinct_witnesses")
    if names:return output(U,"pair_not_complete")

def alternatives(cond,facts,t):
    if not has(r"\bor\b",cond) or has(r"\b(?:no|not|without|neither|and)\b",cond):return
    branches=re.split(r'\bor\b',cond,flags=re.I)
    if any(len(concepts(b))<2 for b in branches):return
    for b in branches:
        need=concepts(b)
        found=[];denied=False
        for i,s in facts:
            if not need<=concepts(s):continue
            if factneg(s) or has(r"\bun\w+ed\b",s):denied=True
            elif certain(s) and not has(r"\b(?:if|unless|or)\b",s):found.append(i)
        if found and not denied:return agreed(t,found[:1],"sufficient_alternative")

def condition(t,z,facts):
    if not facts or t["confidence"]<.8 or t["force"]==U:return
    cond=t["cond"]
    direct=z["overlap"]>=.88 and z["verb"] and (z["actor_same"] or not z["actor"])
    # "Responsible for deciding whether X" establishes the assignment, not the truth of X.
    assign=r"\b(?:responsible for|assigned to|charged with) (?:determin\w*|decid\w*|ascertain\w*|investigat\w*) whether\b"
    if has(assign,cond) and z["actor_same"] and z["verb"] and t["mode"]=="if":
        for i,s in facts:
            if not has(assign,s) or not certain(re.sub(assign,"assigned",s,flags=re.I)):continue
            if factneg(s) or not set(keys(z["actor"]))<=concepts(s):continue
            need=concepts(cond)
            if len(need&concepts(s))>=.68*len(need) and concepts(z["action"])<=concepts(t["text"]):
                return agreed(t,[i],"assignment_confirmed")
    if not direct:return
    if t["mode"]=="if":
        if has(r"\bboth\b",cond):
            return two(cond,facts,t)
        branch=alternatives(cond,facts,t)
        if branch:return branch
    if len(facts)!=1:return
    i,s=facts[0]
    if not certain(s):return
    need=concepts(cond)-{"action","act","conduct"}
    given=concepts(s)
    if not need or not need<=given:return
    if has(r"\b(?:or|and)\b",cond) and not (has(r"\bno\b",cond) and has(r"\bno\b",s)):return
    exclude=re.search(r"\bexcept\s+((?:section|subsection|paragraph|part|chapter)\s+\S+)",t["main"],re.I)
    if exclude:
        ref=exclude[1].strip(".,;")
        if not has(r"\b(?:outside|excluding|not under|other than|apart from)\s+"+re.escape(ref)+r"(?!\w)",s):
            return output(U,"reference_exception_unresolved")
        if len((concepts(t["main"])-concepts(ref))&given)<2:return
    elif has(r"\b(?:except|subject to|excluding|other than)\b",t["main"]):return
    negative=factneg(s)!=factneg(cond)
    # A successful comparison must also establish the correct polarity.
    if t["mode"]=="unless" and negative and factneg(s) and not factneg(cond) and t["state"]=="failed":
        return agreed(t,[i],"negative_exception_confirmed")
    if t["mode"]=="if" and not negative and (t["state"]=="met" or (factneg(cond) and has(r"\bno\b",s))):
        return agreed(t,[i],"condition_and_act_confirmed")

def exception(c,t,z):
    s=t["text"];facts=c["facts"]
    if z["overlap"]<.85 or not z["verb"]:return
    m=re.match(r"(?:except for|except|other than|apart from|excluding)\s+([^,]+),",s,re.I)
    if m and len(c["choices"])==1 and t["force"]!=U and t["confidence"]>.85 and z["actor_same"]:
        group=concepts(m[1])
        if not group:return
        found=[]
        for i,f in facts:
            if not group<=concepts(f) or not certain(f):continue
            if not has(r"\b(?:is|are|was|were)\s+not\b",f):return output(U,"excluded_or_conflicting_group")
            if not set(keys(z["actor"]))<=concepts(re.split(r"\b(?:is|are|was|were)\b",f,1,flags=re.I)[0]):continue
            found.append(i)
        if found:return agreed(t,found[:1],"outside_exception")
    m=re.search(r"\bexcept\s+([^,.]+)[.]?$",s,re.I)
    if not m or len(c["choices"])!=2:return
    group=concepts(m[1])
    if not group:return
    for other in c["choices"]:
        if other==t or other["force"]==U or other["confidence"]<.85:continue
        part=other["text"].split(",",1)
        if len(part)!=2 or concepts(part[0])!=group:continue
        if not concepts(z["action"])<=concepts(part[1]) or not concepts(z["actor"])&concepts(part[1]):continue
        hits=[(i,f) for i,f in facts if group<=concepts(f)]
        if hits and all(certain(f) and not factneg(f) and
                        any(concepts(v)==group for v in re.split(r'\b(?:is|are|was|were|at|in)\b',f,flags=re.I))
                        for _,f in hits):
            return agreed(other,[hits[0][0]],"explicit_alternative")

def attributes(c,base):
    if base["reason"]!="bound_role":return
    for t in c["choices"]:
        if t["index"] not in base["sources"]:continue
        m=re.search(r"\b(?:with|bearing|carrying|having)\s+(?:an? |the )?(\w+)\s+(\w+)[.]?$",t["text"],re.I)
        if not m:continue
        attr=concepts(m[0])
        # The property and what it modifies must come from the same cited fact.
        if not any(i in base["sources"] and attr<=concepts(f) and certain(f) and not factneg(f)
                   for i,f in c["facts"]):
            return output(U,"property_not_established")
    return None

def classification(t,z):
    # A negative classification addresses the object, independent of the duty to act.
    m=re.search(r"\b(?:shall|must|may) not be (?:considered|treated|counted|classified|regarded|deemed)\b",t["main"],re.I)
    if not m or t["mode"]!="none" or not has(r"\b(?:count\w*|classif\w*|treat\w*|regard\w*|deem\w*|consider\w*)\b",z["action"]):return
    a,b=t["main"][:m.start()],t["main"][m.end():]
    if has(r"\b(?:required|necessary|obligated|prohibited|authorized|permitted)\b",b):return
    relevant=concepts(z["action"])
    if not concepts(b)&relevant or len(concepts(a)&relevant)<2:return
    party=re.search(r'\bby\s+([^,]+)$',a,re.I)
    if party and not concepts(party[1])<=relevant:return output(U,"classification_role_missing")
    if z["overlap"]>=.68:
        return output(B,"negative_classification",[t["index"]])
