"""Use only the named party's facts; keep recipient, actor and consulted party separate."""
import re
from roles06 import frame
from scope07 import (tokens,tokenized,search,terms,UNKNOWN,neg,predicate_actor,qualparts,
                     left_holder)
from corpus05 import U
from second05 import output

ASSIGN=re.compile(r"\b(?:appointed|designated|named|elected|selected|assigned|certified|engaged)\s+([A-Z][\w-]*)\s+(?:to be|as)\s+(.+)$")
COPULA=re.compile(r"\s+(?:currently |now )?(?:is|was|serves as|became|has become|has been|acts as|holds the position of)\s+")
WEAK=r"\b(?:met|interview\w*|apply|applied|formerly|once|former|unconfirmed|recommended|previously|never|only requested|seeks?|wants?|coached|nominated|declined|refused|proposal|asked|might|intends?|would|hopes?|previous|expired|witnessed|introduced|used to|no longer)\b"
def cleanrole(s):
    return tokens(s)-tokens("appointed designated selected assigned named elected currently duly serving")
def links(facts):
    for i,f in facts:
        for seg in re.split(r";\s*|\s+and\s+(?=[\w -]{1,45}\s+(?:was|is|serves as)\b)",f.strip(' .')):
            appos=re.match(r"^The ([a-z -]+?) ([A-Z][a-z]+) (?:is|was|has|will)\b",seg)
            if appos:yield i,appos[2],appos[1]
            if search(WEAK,seg) or UNKNOWN.search(seg) or neg(seg):continue
            m=ASSIGN.search(seg)
            if m:yield i,m[1],m[2]
            x=COPULA.split(seg,1)
            if len(x)==2:
                yield i,x[0],x[1]
                yield i,x[1],x[0]
def name(s):
    return bool(re.fullmatch(r"[A-Z][a-z]+(?: [A-Z][a-z]+)?",s)) and not search(r'^(The|This|That|Each|All|An|A|Those|Such|Every|Any)\b',s)
def detail(i,h,a,status,refs,why):
    return dict(sentence=i,holder=h,asked=a,identity=status,qualification="",
                eligibility="not_stated",identity_facts=refs,is_exception=False,relation=why)
def anchored(c,b,model):
    facts=c["facts"]
    if not facts:return
    pairs=list(links(facts))
    findings=[];mentions=[]
    for t in c["choices"]:
        s=t["text"];m=frame(s)
        if not m or t["mode"]!="none" or t["force"]==U or t["confidence"]<.83:continue
        if search(r"\b(?:except|unless|other than|apart from|if|only|otherwise|notwithstanding|subject to)\b",s):continue
        a,v,linked=predicate_actor(c["q"],s)
        if not a:continue
        body=s[m[0].end():]
        h=left_holder(s,s[:m[0].start()].strip())
        if not h or not tokens(v) or len(terms(h))>18:continue
        if search(r"\b(?:but|instead|override|when|before|until|provided)\b",body):continue
        required=tokenized(body)
        if not linked and not (required and tokenized(v)[:1]==required[:1]):continue
        if name(a) and any(search(r'\b'+re.escape(a)+r'\b',f) for _,f in facts) and tokens(v)<=tokens(body):
            wanted=cleanrole(h)
            matches=[i for i,person,title in pairs if person==a and cleanrole(title)==wanted]
            if len(matches)==1 and wanted:
                findings.append((t,h,a,matches[0],"explicit_role_fact"))
            elif any(search(r"\b"+re.escape(a)+r"\b",f) and search(WEAK,f) for _,f in facts) or any(person==a for i,person,title in pairs):
                mentions.append((t,h,a))
        # Identify the target of the same act without using facts about other recipients.
        src=re.fullmatch(r"(.+?)\s+(to|from)\s+(?:the |a |an )?([\w -]+)[.]?",body.strip(),re.I)
        req=re.fullmatch(r"(.+?)\s+(to|from)\s+([A-Z][a-z]+)",v.strip())
        if not src or not req or src[2].lower()!=req[2] or tokens(src[1])!=tokens(req[1]):continue
        if tokens(a)!=tokens(h) or not name(req[3]):continue
        hits=[i for i,person,title in pairs if person==req[3] and cleanrole(title)==cleanrole(src[3])]
        if len(hits)==1:findings.append((t,h,a,hits[0],"named_recipient"))
        elif any(req[3] in f and search(WEAK,f) for _,f in facts) or any(who==req[3] for _,who,_ in pairs):
            mentions.append((t,h,a))
    if len(findings)==1:
        t,h,a,i,why=findings[0]
        if b["answer"] not in (U,t["force"]):return
        z=detail(t["index"],h,a,"same",[i] if i else [],why)
        return dict(**output(t["force"],why,[t["index"],i]),assessment=z,provisions=b["provisions"])
    if not findings and mentions and len(c["choices"])>1:
        t,h,a=mentions[0]
        # Never veto a different statement using the subject of an unmatched action.
        if any(alt["index"] in b["sources"] and alt["index"]!=t["index"]
               and (not frame(alt["text"]) or search(r'\b(?:except|other than|unless)\b',alt["text"]))
               for alt in c["choices"]):
            return
        z=detail(t["index"],h,a,"unresolved",[],"no_matching_role_fact")
        return dict(**output(U,"no_matching_role_fact"),assessment=z,provisions=b["provisions"])

def indirect(t,z,a,act,body,identity):
    # A consultation mention is insufficient for the primary position; distinguish the recipient too.
    s=t["text"]
    if not search(r"\b(?:consult\w*|advice|concurrence|consent)\b",s):return
    if identity<.06 and tokens(a) and tokens(a)<=tokens(s) and not (tokens(a)&tokens(z["holder"])):
        return "secondary_party_only"
    if identity<.85:return
    target=r'\b(?:to|from)\s+((?:the|a|an) [\w -]+)[.]?$'
    m=re.search(target,body.strip(),re.I);q=re.search(target,act.strip(),re.I)
    if m and q and tokens(q[1])<=tokens(s) and tokens(m[1]).isdisjoint(tokens(q[1])):
        return "different_recipient"
