"""Qualification-aware, text-only review of 0.6c. One input contract for offline and live use."""
from pathlib import Path
import re
from scope07 import (left_holder,predicate_actor,MODAL,qualparts,tokens,tokenized,name_features,q_features,
                     neg,search,prob,UNKNOWN,terms,split_role,primary,RANK)
from reader06c import predict as previous,load_c
from reader06 import clauses
from second05 import load as previous_extra,evaluate,output
from train07 import load
from reader05 import load05,score
from freeze05 import config
from binding04 import load as legacy,decision_rows,original
from check01 import check
from corpus05 import U,B,D,P
from relations07 import anchored,indirect

def state(root):
    from lock06c import check_locked
    check_locked(root)
    return dict(legacy=legacy(root),language=load05(root),settings=config(root),extra=previous_extra(root),
                previous=load_c(root),model=load(root))

def analyze_one(r,state):
    # Deliberately use the same example and clause group size in both inference modes.
    old=state["legacy"]
    earlier=original([r],old[2])
    p=decision_rows([r],*old[:2],earlier)[0]
    ns=[item["sentence"] for item in r["clauses"]]
    refs=sorted({ns[i] for i in p["chosen"]})
    best=max(zip(ns,p["scores"]),key=lambda a:a[1][0],default=(None,None))[0]
    prior=dict(v3=earlier[0],v4=p["prediction"],refs=refs,reason=p["reason"],route=r["route"],best=best,
               coordinated=len(ns)!=len(set(ns)))
    c=score(state["language"],r["passage"],r["question"],prior)
    b=evaluate(c,state["settings"],state["extra"])
    before=previous(c,b,state["previous"])
    return c,b,before

def resolve(actor,h,facts):
    """Keep statements naming the same individual. A mention in someone else's record proves nothing."""
    head,lim,exception=qualparts(h)
    if not actor or not tokens(actor):return actor,[],False
    bound=[];ambiguous=False
    anchor=re.escape(actor.strip())
    for i,s in facts:
        s=s.strip(" .")
        m=re.search(r'^(?:the |this )?'+anchor+r"\s+(?:(?:is|was|serves as|became|has been|works as|holds the role of)\s+)(.+)$",s,re.I)
        if not m and actor[:1].isupper():
            m=re.search(r"\b(?:appointed|designated|elected|named|selected) "+anchor+r"\s+(?:as |to be )?(.+)$",s,re.I)
        if m:
            if UNKNOWN.search(s) or search(r"\b(?:could|might|may|formerly|previously|if|said|alleged)\b",s):
                ambiguous=True
            elif tokens(m[1])&tokens(h):
                bound.append((i,m[1]))
        elif actor[:1].isupper() and re.match("^"+anchor+r"\s+",s) and lim and tokens(s)&tokens(lim):
            bound.append((i,s[len(actor):]))
        elif (lim and tokens(head) and tokens(head)<=tokens(actor) and
              re.match(r"^(?:the |this |an? )?"+re.escape(re.sub(r"^(?:the|an?|this) ","",actor,flags=re.I))+r"\b",s,re.I)
              and (tokens(s)-tokens(head))&tokens(lim)):
            bound.append((i,s))
    if not bound:return actor,[],ambiguous
    if actor[:1].isupper() and not any(tokens(head)&tokens(s) for i,s in bound):
        return actor,[],True
    desc=" ".join(s for _,s in bound)
    return desc if actor[:1].isupper() else actor+" "+desc,[i for i,_ in bound if i],ambiguous

def modality(t):
    s=t["text"]
    m=MODAL.search(s)
    if not m:return U
    v=s[m.end():].strip()
    if search(r"^(?:not (?:be (?:obliged|required|compelled|necessary)|have to)|be (?:permitted|required|authorized|forbidden)|not (?:later|less|more|earlier)|only\b)",v):return U
    if search(r"^(?:no |neither )",s) or search(r"^(?:not|never)\b",v) or m[0].lower()=="cannot":return B
    return P if m[0].lower() in ("may","can") else D

def incomplete(limit,actor):
    """Shared words do not prove that the qualifying event happened to this person."""
    data=tokens(actor)
    proposed=r"\b(?:plans? to|about to|intends? to|hopes? to|may later|will|scheduled to|expects? to|seeks? to|wants? to)\b"
    if search(proposed,actor) and not search(proposed+r"|\b(?:desiring|wishing|seeking|intent)\b",limit):
        return "prospective"
    if search(r"\b(?:appl(?:ied|ying) for|awaiting|application pending|has requested|seeking approval|asked for)\b",actor) and search(
        r"\b(?:received|granted|holds?|holding|issued|owns?|licensed|approved|registered|authorized|certified|completed)\b",limit):
        return "request_only"
    if not search(r"\bor\b",limit):
        tests=re.split(r"\band\b",limit,flags=re.I)
        if len(tests)>1 and all(len(tokens(k))>=2 for k in tests):
            parts=[tokens(k)-tokens("has is being been holds received has been one under requirement of") for k in tests]
            if any(not (part&data) for part in parts if part):return "missing_conjunct"
        numbers=lambda s:set(re.findall(r"\b(?:section|paragraph|part|article)\s+(\d+\w*)\b",s,re.I))
        if numbers(limit) and numbers(actor) and not numbers(limit)<=numbers(actor):return "other_section"
        for m in re.finditer(r"\b([a-z-]+)\s+(?:permit|certificate|licen[cs]e|registration|endorsement|credential)\b",limit,re.I):
            if m[1].lower() in {"the","a","an","that","its","this","any","such"}:continue
            if tokens(m[1])-data and search(r"\b(?:permit|licen[cs]e|certificate|registration|endorsement|credential)\b",actor):
                return "unmatched_credential"

def review(c,b,before,model):
    """The override only covers a separable subject in an explicit provision."""
    rules=c["choices"];q=c["q"]
    if rules and c["facts"]:
        matched=anchored(c,before,model)
        if matched:return matched
    if len(rules)!=1:return before
    t=rules[0];s=t["text"];m=MODAL.search(s)
    if not m or (len(clauses(t["main"]))!=1 and len(MODAL.findall(t["main"]))>1):return before
    hint=before["provisions"][0]["text"] if len(before["provisions"])==1 else ""
    h=left_holder(s,hint)
    h=re.split(r",\s*(?:by (?:regulation|order|rule)|in accordance with|consistent with|pursuant to|through the)\b",h,1,flags=re.I)[0].strip()
    if not h or h not in s or h.lower() in {"it","they","there","he","she","this","that"}:return before
    a,act,linked=predicate_actor(q,s)
    if not a or not tokens(a) or search(r"^(?:what|who|how|whether|under|from|according|as|if|does|is|can|which|why)\b",a):return before
    if search(r"\b(?:and|or) (?:may|shall|must|can)\b",s[m.end():]) or search(r"\b(?:the decision of|assuming|suppose|intends to|whether .+ can)\b",a):return before
    key,limit,exc=qualparts(h)
    if not tokens(key):return before
    expanded,refs,ambiguous=resolve(a,h,c["facts"])
    identity=prob(name_features(h,expanded),model["identity"])[1]
    conditions=prob(q_features(h,expanded),model["qualification"])
    status=["supported","excluded","missing"][int(conditions.argmax())] if limit else "not_stated"
    title_equal=tokens(key)==tokens(split_role(expanded)[0])
    relation="same" if identity>=.80 else "other" if identity<.10 else "unresolved"
    # The network can flag a change without supplying evidence. Require support from the text.
    positive=bool(tokens(expanded)&tokens(key))
    negative=bool(neg(expanded) or search(r"\b(?:different|outside|declin\w*|keep|retai\w*|accept\w*|refus\w*|revoked|expired)\b",expanded))
    if exc and search(r"\b(?:excluding|other than|except for|apart from)\b",a):
        status="supported" if tokens(limit)<=tokens(a) else "missing"
    extra=tokens(expanded)-tokens(key)
    evidence=extra&tokens(limit)
    facts=c["facts"]
    if exc and neg(expanded) and not neg(limit) and not search(r"\bor\b",limit):
        # Rejecting an essential element of a conjunctive exception defeats the exception.
        first=re.split(r",|\band\b|\bwith\b",limit,1,flags=re.I)[0]
        required=tokens(first)-tokens("one anyone person those individual")
        if required and required<=extra and required<=tokens(re.split(r"\b(?:no|without|not|never)\b",expanded,1,flags=re.I)[-1]):
            status="supported"
    if limit and (ambiguous or UNKNOWN.search(expanded) or not extra):
        status="missing"
    if limit and not evidence and not neg(expanded) and status=="supported" and not neg(limit):
        status="missing"
    if limit and exc and status=="excluded" and not neg(expanded):
        # Complete affirmative proof is required to place someone inside a stated exception.
        core=tokens(limit)-tokens("one anyone person those individual")
        if len(core&extra)<max(1,.58*len(core)):status="missing"
    if limit and not exc and neg(limit) and not neg(expanded) and not extra:status="missing"
    if limit and UNKNOWN.search(expanded):status="missing"
    gap=incomplete(limit,expanded) if limit and not exc and relation=="same" else None
    if gap:status="missing"
    detail=dict(sentence=t["index"],holder=h,asked=a,identity=relation,qualification=limit,
                is_exception=exc,eligibility=status,identity_facts=refs)
    span=dict(sentence=t["index"],text=h,begin=s.index(h),end=s.index(h)+len(h))
    def finish(p):
        applied=p is not before
        # Do not claim a rejected intermediate analysis as the reason for a prior answer.
        if not applied and p["answer"]!=U and (relation!="same" or status in ("missing","excluded")):
            return before
        return dict(p,provisions=[span],assessment=dict(detail,applied=applied))
    def stop(why):return finish(output(U,why))
    def yes(y,why):
        return finish(output(y,why,[t["index"],*refs,*[i for i in t["evidence"] if i]]))
    body=s[m.end():]
    shared=tokens(act)&tokens(body)
    ratio=len(shared)/max(1,len(tokens(act)))
    if not (linked or (len(shared)>=2 and ratio>=.55)):return finish(before)
    if gap and linked:return stop(gap)
    if linked:
        reason=indirect(t,detail,a,act,body,identity)
        if reason:return stop(reason)
    if any(i for i,_ in facts) and not refs and not limit and not exc:return finish(before)
    if search(r"^\s*(?:(?:not|never)\s+)?be\b",body) and not hint:return before
    simple=not search(r"[;]|\b(?:unless|but|otherwise|until|if|prior to|after|before|during|provided|upon|only when|while|whenever|subject to|except|under the condition)\b",body)
    act_ok=(linked or (len(shared)>=4 and ratio>.8 and tokenized(act)[:1]==tokenized(body)[:1])) and (ratio>=.5 or (len(shared)>=3 and ratio>=.37))
    clear=modality(t)
    if limit and (negative or exc) and status=="excluded" and max(conditions)>.8 and (evidence or negative):
        return stop("contrary_qualification" if not exc else "inside_exception")
    if relation=="other" and not title_equal:
        # Omit weak lexical guesses where a single unexplained name could be a bound party.
        if not linked or (a[:1].isupper() and len(terms(a))==1 and not refs):return finish(before)
        if tokens(key)==tokens("person") and not negative and (
            (status=="supported" and len(evidence)>=2) or any(
             tokens(a)<=tokens(f) and len(tokens(limit)&tokens(f))>=2 and not neg(f) for _,f in facts)):
            return finish(before)
        if (limit or bool(set(terms(a))&RANK) or search(r"\b(?:on behalf of|working for|rather than|assisting|without|independent|outside|different|former)\b",a)):
            if not positive or not (tokens(primary(a))&tokens(primary(key))) or negative:
                return stop("different_legal_actor")
    if limit and relation=="same" and status=="missing" and linked and not refs:
        if (not extra or ambiguous or UNKNOWN.search(a) or not evidence) and not facts:
            return stop("unproven_qualification")
    if relation!="same" or not positive or status not in ("supported","not_stated") or ambiguous:
        return finish(before)
    if not act_ok or clear==U or (t["force"] not in (clear,U) and not neg(limit)):return finish(before)
    # The role cannot establish an act, timing, alternative remedy, or a second clause on its own.
    if (t["mode"]=="if" and not facts and ratio>.8 and not neg(act) and clear==t["force"] and
        search(r"\bwhere\b",s) and search(r"\bwhere\b",act) and tokens(t["cond"])<=tokens(act)
        and c["old"]["v4"]==clear and not limit):
        return yes(clear,"condition_in_query")
    if t["mode"]!="none" and t["answer"]==U:return finish(before)
    if before["answer"]==clear:
        if (not before["sources"] and (limit or refs) and (simple or t["state"]=="met"
            or (facts and all(not i for i,_ in facts) and any(len(tokens(f)&tokens(body))>=2 for _,f in facts)))):
            return yes(clear,"grounded_role_and_action")
        return finish(before)
    if before["answer"]!=U:return finish(before)
    if search(r"\b(?:unless|but|otherwise|except|other than|apart from|excluding)\b",s[:m.start()]) and not exc:
        return finish(before)
    if (t["mode"]=="if" and t["state"]=="met" and ratio>.9 and clear==c["old"]["v4"]==t["force"]
        and evidence and before["reason"]=="uncertain_condition_scope"
        and any(len(tokens(f)&tokens(t["cond"]))>=3 and not neg(f) and not UNKNOWN.search(f) for _,f in facts)):
        return yes(clear,"verified_role_and_condition")
    if not limit and not refs:return finish(before)
    if limit and not (evidence or (exc and neg(expanded))):return finish(before)
    if not simple or t["mode"]!="none" or ratio<.6:return finish(before)
    if (exc and neg(expanded) and evidence and ratio>=.85 and clear==t["force"] and
        not search(r'\b(?:not|no|without|unless|otherwise)\b',act) and not facts):
        return yes(clear,"exception_ruled_out")
    if refs and t["confidence"]>.85 and t["force"]==clear:return yes(clear,"confirmed_assignment")
    if (b["answer"]==clear or c["old"]["v4"]==clear) and before["reason"] in (
        "different_subject","changed_institution_or_position","recipient_or_status_excluded","distinct_title"):
        if not search(r"\b(?:except|unless|other than)\b",s) or exc:
            return yes(clear,"equivalent_role_and_qualification")
    if not facts and ratio>=.86 and t["force"]==clear and t["confidence"]>.93 and not neg(expanded) and t["match"]>.30:
        return yes(clear,"qualified_actor")
    return finish(before)
