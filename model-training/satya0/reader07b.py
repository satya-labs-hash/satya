"""Second pass over 0.7. Resolve coordinate offices before interpreting a relative clause.
Only text is read. Guarded lexical transformations complement the two trained classifiers.
"""
import re
from functools import lru_cache
from scope07 import (MODAL, EXC, UNKNOWN, tokens, tokenized, qualparts, left_holder, predicate_actor,
                     search, neg, primary)
from reader07 import review as base_review, modality
from roles06 import frame
from corpus05 import U
from second05 import output

UNCLEAR=r"\b(?:unspecified|unstated|unproved|unproven|unverified|unconfirmed|unknown|not stated|not (?:been )?established|is silent|no evidence|not clear|does not (?:show|say|tell|specify)|yet to be|no information)\b"
DEPENDENT=r"(?:assistant|aide|deputy|subordinate|consultant|clerk|counsel|staff member|advis[eo]r|relative|agent|secretary|successor|trainee)"
ANTECEDENT=r"\b(?:or|and)\s+(?=(?:(?:a|an|the|each|any|every|all|such)\s+)?(?:duly |authorized |designated |appointed |certified |qualified |registered |acting )?(?:representatives?|delegates?|agents?|deputies|officers?|directors?|members?|head|chair(?:person|man)?|secretary|employees?|appointees?|managers?|administrators?|agenc(?:y|ies)|instrumentalit(?:y|ies)|units?|boards?|commissioners?|trustees?|staff|officials?|judges?|owner|clerks?|supervisors?|auditors?|inspectors?|alternates?|associates?)\b)"
NEGATIVE=r"\b(?:did not|does not|do not|not|never|no|without|except(?: for)?|other than|excluding|apart from|lacks?|neither|nor)\b"
FUTURE=r"\b(?:will|might|could|hopes?|wants?|intends?|expects?|plans?|awaits?|former(?:ly)?|requests?|scheduled|pending|proposed|applicant|nominee|considering)\b"
SUBS=[
 (r"\b(?:the )?(?:official|person|individual|one) (?:who )?(?:currently )?(?:holds?|holding|occupies|occupying|fills?|filling) (?:the )?(?:position|post|office|role|title) of\b",""),
 (r"\b(?:person|official|individual) who heads\b","head of"),
 (r"\b(?:the )?staff member(?:s)?\b","employee"),
 (r"\b(?:person |individual )?formerly employed\b","former employee"),
 (r"\b(?:has )?(?:since )?left (?:its |their |the )?employment\b",""),
 (r"\btak(?:ing|es?) part(?: in (?:the|this) program)?\b","participating"),
 (r"\band (?:authorized|designated) to act as\b","and authorized"),
 (r"\bauthori[sz]ed to act as\b","authorized"),
 (r"\b(?:person|individual|someone|woman|man) (?:who )?(?:is )?(?:serving|acting|working|employed) as\b",""),
 (r"\b(?:person|individual) (?:who )?(?:holds?|holding) (?:a |an )?([\w -]+?) appointment\b",r"\1 appointee"),
 (r"\b(?:person|individual) appointed for (?:a |an )?([\w-]+ term)\b",r"\1 appointee"),
 (r"\b(?:has |had |is |was |currently )?serving (?:a |an )?suspension\b","suspended"),
 (r"\bturn(?:ed|s|ing)? down\b","declined"),
 (r"\bprior to\b","before"),
 (r"\b(?:gave|gives|giving) (.+?) advice\b",r"advised \1"),
 (r"\b(?:either|one of the)\s+(?=part(?:y|ies))",""),
 (r"\b(?:lawfully|legally)\b","lawfully"),
 (r"\b(?:tasked|assigned)\b","assigned"),
 (r"\b(?:conducting investigations|investigative duties)\b","investigation"),
 (r"\b(?:choice|election)\b","election"),
 (r"\b(?:satisf(?:y|ies|ied|ying)|meet(?:s|ing)?)\b","meet"),
 (r"\b(?:described|listed|set out)\b","listed"),
 (r"\b(?:dependent|rely|relies|relying|depends?) on\b","dependent on"),
 (r"\byearly\b","annual"),
 (r"\bholder of (?:the )?(?:regular )?office acting as (?:a |an |the )?",""),
 (r"\b(?:transport(?:ing)?|carry(?:ing)?)\b","transport"),
 (r"\b(?:provided for|specified) in this (sub)?section\b",r"in this \1section"),
 (r"\b(?:person|woman|man|individual) (?:who )?([a-z]+)ing$",
  lambda m: m[1]+"er"),
 (r"\b(?:person|woman|man|individual) who ([a-z]+)es ([a-z]+)s$",r"\2 \1er"),
 (r"\b(?:employee|former employee) employed by the agency$", lambda m:m[0].split(" employed by")[0]),
 (r"\b(?:person|woman|man|individual) who (?:makes|manufactures) ([a-z-]+)\b",r"\1 maker"),
 (r"\b(?:party|parties)\b","party"),
 (r"\b(?:someone|currently|did|does|do|duly)\b",""),
]
@lru_cache(maxsize=16000)
def normalize(s):
    text=s.lower().replace("’","'")
    for pattern,repl in SUBS:
        text=re.sub(pattern,repl,text)
    return " ".join(text.split())

def signature(s):
    return tokens(normalize(s))
def exact(x,y):
    # Do not lose direction in "the officer's assistant" versus "the assistant's officer".
    if not signature(x) or signature(x)!=signature(y):return False
    if bool(search(r"\b\w+ed by\b",x))!=bool(search(r"\b\w+ed by\b",y)):
        return False
    for first,second in ((x,y),(y,x)):
        left,lim,_=qualparts(first)
        if lim and not signature(primary(left))&signature(qualparts(second)[0]):
            return False
        if " of " in first.lower() and " of " in second.lower():
            if not signature(primary(first))&signature(primary(second)):return False
    if bool(search(NEGATIVE,x))!=bool(search(NEGATIVE,y)):return False
    if ("'s " in y or "’s " in y) and " of " in x.lower():
        title=x.lower().split(" of ",1)[0]
        role=re.split("['’]s ",y)[-1]
        if not signature(role)&signature(title):return False
    if bool(re.search(r"\b(?:and|or)\b",x,re.I))!=bool(re.search(r"\b(?:and|or)\b",y,re.I)) and not EXC.search(x):
        return False
    return True

def explicit_alias(h,a,facts):
    matches=[]
    for i,f in facts:
        if UNKNOWN.search(f) or search(FUTURE+"|"+NEGATIVE,f):continue
        m=re.fullmatch(r"(.+?) and (.+?) (?:are|refer to|denote|mean) (?:one and )?the same (?:person|official|individual|entity|office|organization)",f.strip(' .'),re.I)
        if not m:m=re.fullmatch(r"(.+?)(?:,? (?:is )?(?:also )?(?:known as|referred to as|called|abbreviated as)| is also) (.+?)",f.strip(' .'),re.I)
        if m and any(exact(x,h) and exact(y,a) for x,y in ((m[1],m[2]),(m[2],m[1]))):
            matches.append(i)
    return matches

def members(h):
    # Never propagate an exception or a trailing qualification to the wrong conjunct.
    m=re.search(ANTECEDENT,h,re.I)
    if not m or EXC.search(h):return []
    x,y=h[:m.start()].strip(" ,"),h[m.end():].strip()
    if not tokens(x) or not tokens(y) or qualparts(x)[1]:return []
    if search(r"\b(?:jointly|together|both|respectively|collectively|concurrence|approval|consent|consultation|advice|committee of)\b",h):return []
    parts=[x,y]
    link=re.match(r"(.+? of )((?:the )?[\w-]+)$",y,re.I)
    if link and tokens(link[2])==tokens(x.split(" of ")[0]) and " of " in x:
        parts.append(link[1]+x)
    # Shared negative requirement on A or B.
    post=re.match(r"^([\w -]+?)\s+(not (?:dependent|covered|employed|eligible|authorized|qualified|entitled)\b.*)",y,re.I)
    if post:parts=[x+" "+post[2],y]
    elif qualparts(y)[1] and search(r"\b(?:which|who|whose|that|with)\b",y):
        parts=[y]
    return parts

def possession(h,cond,facts):
    # A list of required objects cannot be proved by distributing them among different holders.
    main=re.match(r"(.+?) (?:holds?|has|possesses|carries|owns) (.+)$",cond,re.I)
    if not main or search(r"\b(?:or|not|unless|but|except|without|if)\b",cond):return
    if not (signature(main[1])<=signature(h) or main[1].lower() in {"he","she","it","they"}):return
    needs=[signature(x) for x in re.split(r"\band\b",main[2],flags=re.I)]
    if not all(needs):return
    proves=[];all_seen=set();mine=set()
    for j,f in facts:
        m=re.match(r"(.+?) (?:has|possesses|holds|owns|carries) (.+)$",f.strip(". "),re.I)
        if not m or search(FUTURE+"|"+NEGATIVE+"|"+UNCLEAR,f):continue
        obj=signature(m[2]);all_seen|=obj
        if exact(h,m[1]) and any(n<=obj for n in needs) and not search(r"\b(?:different|other|unrelated|expired|another)\b",m[2]):
            mine|=obj;proves.append(j)
    if proves and all(n<=mine for n in needs):return True,proves
    if all_seen and all(n<=all_seen for n in needs) and not all(n<=mine for n in needs):return False,[]

def review(c,b,before,model):
    p=base_review(c,b,before,model)
    if len(c["choices"])!=1:return p
    t=c["choices"][0];s=t["text"];m=MODAL.search(s)
    if not m:return p
    a,act,linked=predicate_actor(c["q"],s)
    if not a or not tokens(a):return p
    span=p["provisions"][0]["text"] if len(p["provisions"])==1 else ""
    h=left_holder(s,span)
    fr=frame(s)
    if fr and fr[1] and fr[2]>=0:
        h=re.split(r"[,.;]|\s+(?:if|unless|until|under|after|before|for|to (?:a|an|the|each|any))\b",s[fr[2]:],1,flags=re.I)[0].strip()
    if not h or not tokens(h) or h not in s:return p
    if not linked:
        # Repair the doubled consonant of the English gerund when another -ing
        # modifier earlier in the question has been mistaken for the action.
        root=re.match(r"\s*(?:not |never )?([a-z]+)\b",s[m.end():],re.I)
        if root and re.search(r"[^aeiou][aeiou][b-dgmnprt]$",root[1],re.I):
            g=root[1]+root[1][-1]+"ing"
            hit=re.search(r"\s+"+re.escape(g)+r"\b",act,re.I)
            if hit:
                a,act,linked=(a+" "+act[:hit.start()]).strip(),act[hit.start():].strip(),True
    key,lim,exc=qualparts(h)
    body=s[m.end():]
    facts=c["facts"]
    def answer(y,why,identity="same",status=None,extra=(),qual=None):
        part=dict(sentence=t["index"],holder=h,asked=a,identity=identity,qualification=lim if qual is None else qual,
            is_exception=exc,eligibility=status or ("supported" if lim else "not_stated"),
            identity_facts=[i for i in extra if i],applied=True)
        at=s.index(h)
        return dict(**output(y,why,[t["index"],*extra]),assessment=part,
                    provisions=[dict(sentence=t["index"],begin=at,end=at+len(h),text=h)])
    def deny(why,identity="unresolved",status="missing",qual=None):
        return answer(U,why,identity,status,qual=qual)
    # Check the target of the condition, even when the older scorer found the right words elsewhere.
    if linked and p["answer"]!=U:
        if search(UNCLEAR,a) and (lim or len(tokens(h))>=2) and not search(UNCLEAR,h):
            return deny("unstated_role_restriction")
        if search(r"\b(?:serving elsewhere|working elsewhere|outside)\b",a) and search(r"\b(?:no|without|lacks?)\b",a) and len(tokens(a)&tokens(body))>=2 and not neg(h):
            return deny("outside_organizational_scope","other","excluded")
        if search(r"\b(?:no|never|not|without)\b",a) and not neg(h) and not exc:
            after=re.split(r"\b(?:no|never|not|without)\b",a,1,flags=re.I)[1]
            if len(tokens(after)&tokens(h))>=2 and not tokens(h)<=tokens(a[:len(a)-len(after)]):
                return deny("qualified_title_denied","other","excluded")
        pref=re.split(r"\b(?:carrying out|assisting|acting for|employed by|working for|reporting to|who|that|whose|with|who received|serving as)\b",a,1,flags=re.I)[0]
        if (search(r"^(?:a |an |the )?"+DEPENDENT+r"\s+(?:of |to |for |working |carrying |assisting )",a)
            or (search(r"\b(?:clerk|assistant|aide|deputy)\b",pref) and search(r"\b(?:carrying out|assisting|reporting to)\b",a))) and not tokens(primary(pref))&tokens(key):
            return deny("dependent_distinct_from_office","other")
        if re.search(r"['’]s\s+",pref) and signature(key)<signature(pref):
            poss=re.split("['’]s ",pref)[-1].strip()
            if signature(poss).isdisjoint(signature(key)) and not re.search(r"\b(?:choice|decision|election|act|action|refusal|failure|attempt|plan|option|use|right|power|duty)\b|\bof$",poss,re.I):
                return deny("separate_possessive_actor","other")
        if fr and fr[1] and fr[2]>=0 and not tokens(pref)&tokens(key) and search(r"\b(?:received|given|sent|from|by)\b",a):
            return deny("recipient_not_actor","other")
        if facts:
            joined=" ".join(f for _,f in facts)
            if search(r"^(?:upon|after|following)\b",s) and (
                search(r"\b(?:scheduled|planned|on the calendar|intends? to)\b",joined) and len(facts)==1 or
                search(r"\bwritten\b",s[:m.start()]) and search(r"\bonly (?:oral|verbal)\b",joined) and not search(r"\bwritten\b",joined)):
                return deny("prerequisite_not_completed","same","missing",s.split(",")[0])
            if t["mode"]=="if" and search(r"\b(?:a different|an unrelated|another)\b",joined) and len(facts)==1 and tokens(joined)&tokens(act):
                return deny("different_object","same","missing",t["cond"])
    proof=possession(h,t["cond"],facts) if facts and t["mode"]=="if" else None
    if proof and not proof[0] and linked and p["answer"]!=U:
        return deny("qualification_belongs_to_another","same","missing",t["cond"])
    if p["answer"]!=U or not linked:return p
    if UNKNOWN.search(a) or search(UNCLEAR+"|"+r"\b(?:no longer|awaiting|scheduled to|merely|might|proposes?|plans? to|will|expected to|intends? to|seeks permission|only applied)\b",a):return p
    clear=modality(t)
    if clear==U or t["confidence"]<.80 or search(r"\b(?:unless|provided that|but|otherwise|notwithstanding|subject to|only if|prior to|until|except when|jointly|together)\b|;",s):return p
    if search(r"^(?:on|upon|after|before|in|when|if|under|unless|except|where|while|during)\b",s):return p
    if search(r"\b(?:except|unless|but|if|only|rather than|instead of|not|never|without)\b",act) and not search(r"\bwithout\b",body):return p
    if len(tokens(act)&tokens(s))/max(1,len(tokens(act)))<.8:return p
    if len(MODAL.findall(s))!=1 and not search(r"\b(?:that|which)\b[^,.]{1,60}\bmay require\b",body):return p
    refs=[];reason=None
    aliases=explicit_alias(h,a,facts)
    if aliases:
        reason="explicit_identity_equivalence";refs=aliases
    elif any(exact(part,a) for part in members(h)):
        reason="coordinate_role_match"
    elif fr and fr[1] and fr[2]>=0 and search(r"\bit$",h) and exact(h+" "+s[:m.start()],a):
        reason="passive_role_and_object"
    elif exact(h,a):
        reason="equivalent_title_and_conditions"
    elif exc and signature(key)|signature(lim)==signature(a) and neg(a) and not neg(lim):
        reason="explicitly_outside_exception"
    if not reason:return p
    if t["mode"]!="none":
        if not proof or not proof[0]:return p
        refs+=proof[1]
    elif any(i and i not in refs for i,_ in facts):return p
    if reason=="equivalent_title_and_conditions" and not lim and not proof and not (
        normalize(h)!=h.lower() or normalize(a)!=a.lower() or
        (tokens(h)==tokens(a) and tokenized(h)!=tokenized(a)) or
        (len(tokens(h))>=2 and t["force"]==clear and t["match"]>.1 and tokenized(a)==tokenized(h) and len(tokens(act))>=4)):
        return p
    if t["force"]!=clear and c["old"]["v4"]!=clear:return p
    if search(r"\b(?:other than|unless|until|during|after|before|when|where|if|only|except|under section|within|more than|less than)\b",body) and not proof and (
        t["force"]!=clear and c["old"]["v4"]!=clear or len(tokens(act)&tokens(body))<3):return p
    # Do not certify a secondary participant as the sole holder of a joint power.
    if search(r"\band\b",h) and reason=="coordinate_role_match" and search(r"\b(?:joint|unanimous|both|collective|agreement|consent|concurrence|concert)\b",s):return p
    return answer(clear,reason,extra=refs,qual=t["cond"] if proof else None,status="supported" if proof else None)
