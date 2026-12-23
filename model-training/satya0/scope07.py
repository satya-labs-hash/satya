"""Separate nominal identity, eligibility and action. No test identifiers in this module."""
import re
from functools import lru_cache
import numpy as np
from roles06 import norm,terms,focus,overlap,parse_actor
from review06b import refocus
from binding04 import forward

# Canonical forms are lexical features. Polarity is retained separately.
SYNONYMS=[
    "person individual","agency agencies","license licence licensed licensing",
    "choose choosing elect electing election opt opting","ask request requesting asking",
    "send transmit sending transmitting submit submitting submission","give giving deliver delivering",
    "file filed filing brought bring bringing","keep maintain keeping maintaining kept retain retaining",
    "decline declining refuse refusing optout reject rejecting","complain complaint",
    "allege allegation alleges alleging alleged","retaliation reprisal","pay payment paid payout",
    "fraud fraudulent","authority authorization authorized authorised authorize authorizing empowered",
    "qualified qualification qualifies qualifying","entitled entitlement","covered cover coverage",
    "register registered registration","designate designated designation","appointed appointment appoint appointing",
    "approve approved approval","obtain obtaining get getting","hold holding holds held",
    "participate participating participation","practicing practising practice",
    "permission consent","admit admitted admission","notify notification notifying",
    "certify certification certified","employ employing employed employment",
    "violates violation violated violate","access accessing","reveal disclosing disclose revealing",
    "apply applying application","waive waiving waiver","claim claiming claimed","seek seeking sought",
    "ineligible eligibility eligible","insurance insured insure","supervise supervising supervision",
    "represent representing representation represented","assign assigned assignment",
    "determine determining determination","grant grants granted granting",
    "reimbursement reimburse","establish establishing established create creating created form forming",
    "receive received receiving receipt","challenge appeal appealing","spouse husband wife"]
LEX={word:group.split()[0] for group in SYNONYMS for word in group.split()}
DROP=set(("the a an that its their such each all any this these those of for and or whom who which what in from "
          "whose by into to before after with being was been is has were have having are under here his her our "
          "may must shall can said it such s as at there he she them they which than when one whether where "
          "no not neither nor never without only also other some specifically specified all").split())
NEG=re.compile(r"\b(?:no|not|never|neither|without|lacks?|lacking|outside|excepted|ineligible|unqualified|unsigned|unlicensed|unauthori[sz]ed|unregistered|unapproved|uncertified|absent|expired|revoked|cancelled|suspended|excluded|denied|failed to|has yet to)\b",re.I)
UNKNOWN=re.compile(r"\b(?:unclear|uncertain|unconfirmed|unknown|unverified|not specified|no evidence|no record|does not (?:establish|state)|not established|silent|unresolved|unspecified|not known|may have|unclear whether)\b",re.I)
EXC=re.compile(r"\b(?:except(?: for)?|excluding|apart from|other than|unless|but not|save for|with the exception of)\b",re.I)
MODAL=re.compile(r'\b(?:may|must|shall|cannot|can)\b',re.I)
LIMIT=re.compile(
 r"\b(?:who|whose|which|that|where|when|in which|to which|for which|to whom|by whom|with(?:out)?|"
 r"subject to|responsible for|entitled to|involved in|concerned in|eligible for|having|holding|possessing|"
 r"participating|desiring|wishing|wanting|seeking|cover(?:ed|ing)|owing|owed|making|applying|receiving|"
 r"representing|operating|acting|serving|working|practicing|practising|engaging|identifi(?:ed|able)|"
 r"authorized|appointed|designated|commissioned|assigned|admitted|employed|selected|accepted|listed|licensed|"
 r"required|certified|accused|handling|alleging|approved|registered|enrolled|named|described|specified|"
 r"defined|qualified|provided|engaged|affected|filed|filing|bringing|granted|outside|excluded|"
 r"given|performing|claiming|insured|protected|listed|separated|examining|governed)\b",re.I)
RANK=set("vice deputy assistant associate interim acting acting-designate former ex alternate subordinate private outside prospective retired incoming temporary trainee".split())
ROLE=set("person employee judge court official officer board agency head director commissioner secretary administrator candidate member authority adviser representative owner claimant applicant inspector applicant holder individual counsel manager auditor firm committee service agent employer witness spouse child worker carrier beneficiary company institution organization department lender respondent commissioner bank employee official eligible supervisor recipient council coordinator office commission president trustee treasurer relative partner lawyer consultant".split())

def replace(s):
    s=s.lower().replace("’","'")
    for pattern,to in (
        (r"\b(?:united states of america|united states|u\.s\.a?\.?|federal)\b","federal"),
        (r"\bfederal bureau of investigation\b","fbi"),
        (r"\b(?:whose|a|the|their|his|her) marriage (?:ended|was dissolved)\b","with a former spouse"),
        (r"\b(?:not licensed|unlicensed)\b","not licensed"),
        (r"\b(?:set|setting) up\b","establish"),(r"\bopt(?:s|ed|ing)? out\b","optout"),
        (r"\b(?:under|within) the coverage of\b","covered by"),(r"\b(?:past[- ]due|overdue)\b","delinquent"),
        (r"\b(?:who )?(?:was|is|has been|had been)\b"," "), (r"\b(?:in|to) which\b","where")):
        s=re.sub(pattern,to,s)
    return s
def canonical(w):
    return norm(LEX.get(w,w))
@lru_cache(maxsize=30000)
def tokenized(s):
    return tuple(canonical(w) for w in terms(replace(s)) if w not in DROP)
def tokens(s):return set(tokenized(s))
def neg(s):return bool(NEG.search(s))
def esc(s):return bool(EXC.search(s))
def search(p,s):return bool(re.search(p,s,re.I))

def split_role(text):
    s=text.strip(" ,.;")
    m=LIMIT.search(s)
    if m and tokens(s[:m.start()]):return s[:m.start()].strip(" ,("),s[m.start():]
    return s,""

def left_holder(s,hint=""):
    # If present, a leading subordinate clause ends before the main subject.
    m=MODAL.search(s)
    if not m:return hint
    left=s[:m.start()].strip(' ,“"')
    if re.match(r"\s*(?:not\s+)?be\s+",s[m.end():],re.I):
        return hint
    if re.match(r"^(?:after|before|if|for|when|whenever|upon|on|except|subject to|notwithstanding|in|at|during|as|unless|within|under|pursuant|without)\b",left,re.I):
        if "," not in left:return hint
        left=left.split(",",1)[1].strip()
    for side in re.finditer(r",\s*(?:in consultation|with the (?:approval|advice|concurrence|consent)|upon|acting|after|on request|to the extent|under|in accordance|by and with)\b",left,re.I):
        if left[:side.start()].count("(")==left[:side.start()].count(")"):
            left=left[:side.start()].strip()
            break
    left=re.sub(r"^(?:Every|Each|This) (?:calendar |fiscal )?(?:year|day|month|quarter|week) ","",left,flags=re.I)
    left=re.sub(r'^No\s+','',left,flags=re.I)
    if (not tokens(left) or not left or left.lower() in ("it","they","he","she","there") or left not in s
        or search(r"\b(?:states|ruled|provides|says|specifies) that\b",left) or len(terms(left))>56):return hint
    return left

def predicate_actor(q,s):
    # A gerund inside a title or defining relative clause can precede the actual question.
    q=refocus(q)
    q=re.sub(r"\b(?:what is the (?:effect|rule|position|law) (?:for|on)|what about|how about|what follows for)\s+","What follows about ",q,flags=re.I)
    f=focus(q)
    f=re.sub(r'^(?:whether |the (?:decision|proposal) of )','',f,flags=re.I)
    m=MODAL.search(s)
    right=s[m.end():] if m else s
    verbs=[w for w in terms(right) if w not in DROP and w not in {"publicly","directly","promptly","further","again","personally","immediately","subsequently","thereafter","generally","otherwise","voluntarily","knowingly","be"}]
    vs=[canonical(w) for w in verbs[:7]]
    acts=[]
    for a in re.finditer(r"\b\w+ing\b",f,re.I):
        if not a.start():continue
        w=canonical(a[0].lower())
        if w not in vs:continue
        # Nouns in 'the filing of' or names of positions should not win.
        ix=vs.index(w)
        score=(5 if ix==0 else 3 if ix<=2 else 1)
        if re.search(r'\b(?:the|a|an|in|of|on|for|from)\s*$',f[:a.start()],re.I):score-=3
        if re.match(r"\s+(?:of|by|who|and|officer|official|member|manager|board|committee)\b",f[a.end():],re.I):score-=2
        acts.append((score,-a.start()))
    if acts and max(acts)[0]>=2:
        at=-max(acts)[1]
        actor=re.sub(r'\b(?:\w+ly|further|again|may|can|shall|must|to)\s*$','',f[:at].strip(),flags=re.I).strip()
        return actor,f[at:],True
    a,v=parse_actor(q,s)
    if a and tokens(a):return a,v,False
    return "",f,False

def primary(text):
    # In possessive expressions, a person's officer or relative is separate from that person.
    s=re.split(r"['’]s\s+",text)[-1]
    return re.split(r"\b(?:of|at|for|on behalf of|to|by|in|under|from|working|acting)\b",s,1,flags=re.I)[0]

def name_features(h,a):
    th,_=split_role(EXC.split(h)[0]);ta,_=split_role(a)
    p=primary(th);r=primary(ta)
    x,y=tokens(th),tokens(ta)
    i,j=tokens(p),tokens(r)
    ranks=(set(terms(th))^set(terms(ta)))&RANK
    fulla=tokens(a)
    hx=tokenized(p);hy=tokenized(r)
    role={canonical(k) for k in ROLE}
    fam=i&role;other=j&role
    specific=(x-i)-(y-j)
    vals=overlap(x,y)+overlap(i,j)+overlap(x,fulla)+[
       bool(fam),bool(other),bool(fam&other),bool(fam and other and not fam&other),bool(ranks),
       bool(hx and hy and hx[-1]==hy[-1]),bool(hx and hy and hx[0]==hy[0]),
       bool(i and i<=y),bool(j and j<=x),bool(i and i<=fulla and not i&j),
       bool(i and not i&y),bool(i and i&y and not i&j),bool(x and not x&y),
       bool(x-y and y-x),len(specific)>0,
       search(r"\b(?:different|another|outside|independent|unrelated|separate|other than)\b",a),
       search(r"\b(?:of|for|on behalf of|working for|acting for)\b",ta),
       search(r"['’]s\b",ta),search(r"\b(?:who|that|which|whose|where)\b",a),
       bool(y and y<x),bool(x and x<y),bool(i and j and i.isdisjoint(j) and x&y),
       bool(re.search(r"\b(?:or|and)\b",th,re.I) and j<=x),
       bool(i and j and i<=j and len(j-i)==1),bool(tokens(h)&y),
       bool(i and i<=j and x==y and not ranks),bool(x and x<=y and hx and hy and hx[-1]==hy[-1] and not ranks),
       bool(i and not i&j and not j&x and not i&y),bool(set(terms(a))&{"different","other","another"}),
       bool(hx and tokenized(ta) and hx[-1]==tokenized(ta)[-1]),bool(x==y and hx and tokenized(ta) and hx[-1]==tokenized(ta)[-1]),
       bool(x==y and not i&j and hx and tokenized(ta) and hx[-1]!=tokenized(ta)[-1])]
    return np.asarray(vals,float)

def qualparts(h):
    m=EXC.search(h)
    if m:
        return h[:m.start()].strip(" ,("),h[m.end():].strip(" ,()"),True
    head,requirement=split_role(h)
    return head,requirement,False

def q_features(h,a):
    head,req,exc=qualparts(h)
    _,suffix=split_role(a)
    x=tokens(req)-tokens(head)
    y=tokens(a)-tokens(head)
    full=tokens(a)
    deny=neg(a);nreq=neg(req)
    changes=bool((tokens("keep retain accept continue maintain")&y and tokens("decline refuse reject")&x) or
                 (tokens("keep retain accept continue maintain")&x and tokens("decline refuse reject")&y))
    opp=changes or (nreq and not deny and search(r'\b(?:keep|accept|continue|retain|elect|receive)\b',a))
    eqneg=nreq and search(r"\b(?:decline|declines|refuse|refuses|reject|rejects|opt out|forgo)\b",a)
    nums=lambda s:set(re.findall(r"\b\d+[a-z]?\b",s,re.I))
    a1,b1=nums(req),nums(a)
    plain=tokens(req)-tokens("one section chapter title paragraph subsection provision rule part provided under order person")
    vals=overlap(x,y)+overlap(x,full)+overlap(plain,full)+[
       bool(x),bool(y),bool(suffix),deny,nreq,exc,deny!=nreq,exc!=deny,
       bool(x and not x&full),bool(x&full),bool(neg(suffix)),bool(UNKNOWN.search(a)),bool(opp),bool(eqneg),
       search(r"\b(?:outside|neither|never|without|lacks?|lacking|no|not|unqualified|not covered)\b",a),
       bool(a1 and b1 and not a1&b1),bool(a1 and a1<=b1),bool(a1 and not b1),
       search(r'\b(?:except|excluding|other than)\b',a),search(r'\b(?:and|or)\b',req),
       bool(y&tokens("expired denied invalid revoked pending suspended unlicensed")),len(x)>2,
       search(r'\b(?:only|not yet|no longer|failed|refused|rather than|ineligible)\b',a),
       search(r"\b(?:alleged|reported|filed|made|submitted|passed|approval|applied|granted|issued|appointed)\b",a),
       bool(x and len(x&full)/len(x)>=.33),bool(not (tokens(a)-tokens(head))),
       search(r"\b(?:incomplete|has not|lacks|did not|unpaid|unregistered|former)\b",a),
       bool(x and not y),bool(y and not x&y)]
    return np.asarray(vals,float)

def prob(features,weights):
    score=forward(features,weights)
    p=np.exp(score-score.max())
    return p/p.sum()
