"""Experimental query-sensitive extension to frozen Satya-0.5. No filenames or IDs at inference."""
import re
from pathlib import Path
import numpy as np
from focus05 import signals,feats,INTERPRET,IMPOSE,WAIVER,RIGHT,LIMIT,NEG
from reader05 import choose,prob,load05
from language05 import RULE,terms,cw,UNSURE,force_features,normal,factneg,fact_terms
from cases01 import digest,LABELS
from check01 import read,check
from corpus05 import P,B,D,U

def load(root):
    f=root/"satya05b"
    record=read(f/"training.json")
    check(record["source"]==digest(Path(__file__).with_name("focus05.py")),"Training code changed")
    check(record["data"]==digest(f/"weak.jsonl"),"Training data changed")
    check(record["weights"]==digest(f/"focus.npz"),"Wrong weights")
    with np.load(f/"focus.npz",allow_pickle=False) as a:
        return [a[f"arr_{i}"] for i in range(4)],load05(root)["force"]

def output(y,why,refs=()):
    return dict(answer=y,sources=sorted({int(j) for j in refs if j}) if y!=U else [],reason=why)

def role_words(text):
    x=re.sub(r"\b(?:the|this|that|their|there|here|today|now|these|those|one|it|if|when|then|either|otherwise|all|only|such|any|both|every|each|another|other|also|stated|scheduled)\b"," ",text,flags=re.I)
    return set(cw(x))

def frame(c,base):
    """Resolve roles by a statement of identity, not by a name merely appearing in the text."""
    rules=c["choices"]
    if not (1<=len(rules)<=4) or any(len(terms(t["text"]))>25 for t in rules):
        return
    facts=[(k,f) for k,f in c["facts"] if k]
    if not facts:
        return
    if any(re.search(r"\b(?:corrected|replaces?|outdated|age|aged|younger|older|more than|fewer)\b",s,re.I)
           for s in c["sentences"]):
        return
    query=role_words(c["q"])
    bags=[role_words(t["main"]) for t in rules]
    universe=set.union(*bags)
    if not query or not universe&query:
        return
    # Context that only names a different party is not evidence about the queried party.
    extra=query-universe
    descriptions=[role_words(f) for _,f in facts]
    mentioned=extra & set.union(*descriptions)
    if mentioned:
        facts=[(i,f) for i,f in facts if mentioned<=role_words(f)]
    if any(t["mode"]!="none" for t in rules):
        # Require each named component of an AND condition.
        for t in rules:
            cond=t['cond']
            if (t["match"]>.55 and " and " in cond.lower() and len(terms(cond))<18
                and not re.search(r"\b(?:and/or|or)\b",cond,re.I)):
                parts=re.split(r"\band\b",cond,flags=re.I)
                for part in parts:
                    req=fact_terms(part)
                    if not req: continue
                    if not any(req<=fact_terms(f) and not UNSURE.search(f)
                               and not re.search(r"\b(?:someone else|another|different)\b",f,re.I)
                               and factneg(f)==factneg(part) for _,f in facts):
                        return output(U,"incomplete_conjunction")
        if len(rules)>1 and all(t["mode"]=="if" for t in rules) and len({t["force"] for t in rules})>1:
            shared=set.intersection(*bags)
            if len(shared)<1 or len(query&shared)<1:
                return
            matched=[]
            for t in rules:
                cond=fact_terms(t["cond"])
                for j,f in facts:
                    got=fact_terms(f)
                    if cond and cond<=got and not UNSURE.search(f) and factneg(t["cond"])==factneg(f):
                        matched.append((t,j))
            if len(matched)==1 and (not extra or extra<=set.union(*descriptions)):
                t,j=matched[0]
                return output(t["force"],"distinct_fact",[t["index"],j])
            return output(U,"unresolved_alternatives")
        if len(rules)==1 and rules[0]["mode"]!="none":
            t=rules[0]
            cond=fact_terms(t["cond"])
            if re.search(r"\beither\b",t["cond"],re.I) and " or " not in t["cond"].lower():
                for k,f in facts:
                    if (cond-{"either"})<=fact_terms(f) and not factneg(f) and not UNSURE.search(f):
                        if query&role_words(t["main"]) and t["mode"]=="if":
                            return output(t["force"],"one_sufficient_fact",[k,t["index"]])
            if base["answer"]!=U and len(cond)>=2 and not any(
                    (len(cond&fact_terms(f))/len(cond)>=.60 or
                     (factneg(f) and fact_terms(f) and fact_terms(f)<=cond)) and
                    not re.search(r"\b(?:will|tomorrow|might|another|unconfirmed)\b",f,re.I) for _,f in facts):
                return output(U,"unsupported_time_or_subject")
        return
    if len(rules)<2 or len({t["force"] for t in rules})<2:
        return
    shared=set.intersection(*bags)
    if not (shared&query):
        return
    features=[bag-set.union(*(other for j,other in enumerate(bags) if j!=i))
              for i,bag in enumerate(bags)]
    if any(not group for group in features):
        return
    links=[]
    for i,t in enumerate(rules):
        for k,f in facts:
            if not re.search(r"\b(?:is|was|are|were|has|holds?|shows?|assigned to|belongs? to|classified as|identified as)\b",f,re.I):
                continue
            if factneg(f) or UNSURE.search(f):
                continue
            role=role_words(f)&features[i]
            if not role or not (mentioned or len(role_words(f)&bags[i])>=2):
                continue
            if extra-role_words(f) and not (query<=bags[i]|role_words(f)):
                continue
            if t['confidence']>=.8:
                links.append((t,k))
    if len(links)==1:
        t,k=links[0]
        if t["force"]==P and re.search(r"\b(?:banned|prohibited|barred|forbidden)\b",t["main"],re.I):
            return output(U,"inconsistent_cue")
        return output(t["force"],"bound_role",[k,t["index"]])
    if len(links)>1:
        return output(U,"conflicting_identity")
    if (len(query&shared)>=2 and not any(query&w for w in features)
        and not c["old"]["route"]=="binding" and not re.search(r"\b(?:unless|except|otherwise|overrides?)\b"," ".join(c["sentences"]),re.I)):
        return output(U,"no_role_evidence")

def except_clause(c):
    rules=c['choices']
    if not rules or len(rules)>3 or any(len(terms(t["text"]))>24 for t in rules):
        return
    candidates=[t for t in rules if re.search(r"\b(?:except (?!that|when|if|where|as)|other than )",t["text"],re.I)]
    if len(candidates)!=1:
        return
    t=candidates[0]
    left,right=re.split(r"\b(?:except|other than)\b",t["text"],maxsplit=1,flags=re.I)
    if RULE.search(right) and RULE.search(left):
        return
    topic=left if RULE.search(left) else left+" "+right[RULE.search(right).start():] if RULE.search(right) else ""
    specific=right if RULE.search(left) else right[:RULE.search(right).start()] if RULE.search(right) else ""
    needed=fact_terms(specific)-fact_terms(topic)-{"those","dur","mark","who","which","except","other","during","regard"}
    if not needed or not (role_words(topic)&role_words(c["q"])):
        return
    modifiers=role_words(c["q"])-set().union(*(role_words(v["text"]) for v in rules))
    found=[(j,f) for j,f in c["facts"] if needed<=fact_terms(f) and not UNSURE.search(f)
           and not re.search(r"\b(?:applied|requested|asked|waiting|pending)\b",f,re.I)
           and (not modifiers or modifiers&role_words(f) or len(rules)==1)]
    if not found or len({factneg(f) for _,f in found})!=1:
        return output(U,"exception_unresolved")
    k,f=found[0]
    if factneg(f):
        return output(t["force"],"outside_exception",[t["index"],k])
    explicit=[s for s in rules if s!=t and needed<=fact_terms(s["text"])
              and role_words(s["main"])&role_words(c["q"]) and s["confidence"]>.80]
    if len(explicit)==1:
        return output(explicit[0]["force"],"separate_exception_rule",[explicit[0]["index"],k])
    return output(U,"exception_no_replacement")

def evaluate(c,settings,model):
    first=choose(c,**settings)
    q=c["q"]
    if not c["choices"] or any('"' in s or "“" in s for s in c["sentences"]):
        return first
    if c["old"]["reason"]=="different_directions" or c["old"]["coordinated"]:
        return first
    if any(re.search(r"\b(?:priority|overrides?|takes precedence|supersedes?|prevails?)\b",s,re.I)
           for s in c["sentences"]):
        return first
    if any(UNSURE.search(f) for _,f in c["facts"]) and first['answer']==U:
        return first
    richer=except_clause(c) or frame(c,first)
    if richer:
        return richer
    question=role_words(q)
    ranked=sorted([(len(question&role_words(t["text"])),t) for t in c["choices"]],
                  key=lambda z:-z[0])
    n,t=ranked[0]
    s=t["text"]
    if not n or (len(ranked)>1 and n<=ranked[1][0]):
        return first
    limit,waiver,right,ban=signals(s,q)[:4]
    if waiver and re.search(r"\bmay\b.*\b(?:but|and)\b.*\b(?:not|need)\b",s,re.I):
        return first
    if waiver and not re.search(IMPOSE,q,re.I):
        return output(U,"waiver_not_permission")
    if limit and not re.search(INTERPRET,q,re.I):
        return first if first["answer"]==U or not re.search(r"\bnothing in\b",s,re.I) else output(U,"effect_not_action")
    if len(terms(s))<10 and not (limit or right or waiver):
        return first
    if n<3 or n/max(1,len(question))<.44 or t["state"]=="conflict" or first["reason"]=="excluded_modifier":
        return first
    if any(factneg(f) and UNSURE.search(f) for _,f in c["facts"]):
        return first
    z=prob(feats(s,q),model[0])
    answer=LABELS[int(z.argmax())]
    if answer==U or max(z)<.83:
        return first
    if limit or waiver or right:
        if (right and answer==P) or (not right and answer==B):
            if t["mode"]!="none" and not c["facts"]:
                return first
            # Restriction on a means of asserting a right is not
            # necessarily a prohibition on the underlying conduct.
            unseen=question-role_words(s)-set().union(*(role_words(f) for _,f in c["facts"]))
            if right and n/len(question)<.60:
                return first
            if limit and ((len(unseen)>=n and n<5) or (n/len(question)<.64 and n<5)
                          or not (set(terms(s))&set(terms(q))-set("the and which this is it a an in as by may could at to be when all shall can provision chapter section treated from of for or on how about any only with does law that".split()))):
                return first
            if waiver and re.search(r"\bin writing\b",s,re.I) and not any(
                    re.search(r"\b(?:written|in writing)\b",f,re.I) for _,f in c["facts"]):
                return output(U,"form_not_verified")
            return output(answer,"act_in_question",t["evidence"])
    if first["answer"]!=U or t["mode"]!="none" or t["force"]!=answer or t["confidence"]<.80:
        return first
    if ((n>=6 and n/len(question)>=.86 and len(terms(s))>=17)
            or (ban and n>=3 and question<=role_words(s) and len(terms(s))>=10)):
        return output(answer,"corroborated_text",t["evidence"])
    return first
