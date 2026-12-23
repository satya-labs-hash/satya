"""English lexical, negation-scope and fact features. No ID, exam label or section as input."""
import re
from functools import lru_cache
from binding04 import content, stem
from route04 import MARK, terms

FAMILIES = [
 "may can cannot shall must need permitted required authorized forbidden prohibited obligated obliged "
 "optional voluntary compulsory mandatory empowered allowed bound mandated entitled right option duty "
 "discretion responsibility obligation freedom unlawful illegal impermissible never no not nothing "
 "neither nobody none person requires permits orders forbids directs bans prohibits instructs authorizes "
 "choice choose free has have always please only barred voluntary discretion authority power".split(),
 ["shall not","may not","must not","may but","need not","not required","not obligated","not obliged",
  "not prohibited","not forbidden","not permitted","not authorized","not allowed","not to","no duty",
  "no obligation","no right","never be","may in no","no event","at no","in no","may elect","shall never",
  "may never","may choose","must never","may not be required","shall be unlawful","is unlawful",
  "not later","not less","not more","not earlier","not exceeding","without delay","whether or not",
  "does not have","notwithstanding","unlawful for","is to","has to","have to","is entitled",
  "power to","free to","at liberty","may also","as may","shall be","may be","allowed to","is optional",
  "construed to","does not require","shall require","shall authorize","not a duty","not mandatory",
  "does not prohibit","without prejudice","no longer","is under","only if","only when","may only",
 "against the rules","off limits","notwithstanding any","do not","shall in no","no one","no person",
 "exempt from","exempted from","exemption from","not be required","not be obligated"]
]
RULE=re.compile(r"\b(?:may|shall|must|can(?:not)?|need not|permitted|permi(?:ts|ssion|ssible)|authorized|forbid(?:s|den)|prohibit(?:s|ed)|denied|allow(?:s|ed)|entitled|responsibility|oblig(?:ed|ated|ation)|duty|option(?:al)?|discretion|freedom|free to|directs|requires?|required|mandat(?:ory|ed)|empowered|right to|power to|voluntary|compulsory|unlawful|illegal|has to|have to|bound to|barred|bans|banned|choose|choice|off limits|against the rules|always|do not)\b",re.I)
NEG=re.compile(r"\b(?:no|never|not|without|neither|lack(?:s|ed|ing)?|absent|denied|denies|refused|missing|failed|fails|unable|expired|invalid|unpaid|unsigned|inactive|unsealed|unlicensed|unapproved|unregistered|unavailable|unverified|unqualified|ineligible|untimely|uninsured|unmarked)\b|n['’]t\b",re.I)
UNSURE=re.compile(r"\b(?:unknown|unspecified|undetermined|disputed|silent|unclear|unresolved|unconfirmed|whether|not known|unavailable|no (?:record|information|evidence|indication|facts)|not (?:mention|state|show|specify|say|establish|indicate|record)|conflicting|uncertain|not provided|not given)\b",re.I)
COND=re.compile(r'\b(only if|only when|except when|except if|except where|unless|provided that|as long as|in the event that|if|when|whenever|where)\b',re.I)
STOP=set("""a the is are be and or of by at has to does if no without have holds had was been were did
there exists it in as on under about this an with that currently still valid any the its their signed issued
confirmed confirms states record shows reports indicates says file says specifies submitted obtained obtained
not now for neither lack lacking lacks received within whether expressly evidence applies exception
case here us following scenario assumes facts absent missing established such his her he she them was which
then him they those its will it their""".split())
MORPH={"held":"hold","paid":"pay","payment":"pay","filing":"file","filed":"file","granting":"grant",
 "issued":"issue","gave":"give","given":"give","giving":"give","requesting":"request","reviewed":"review",
 "permitted":"permit","admission":"admit","registration":"register","signed":"sign","sent":"send",
 "issuance":"issue","approval":"approve","approved":"approve","denial":"deny","denied":"deny",
 "provided":"provide","requirement":"require","received":"receive","receipt":"receive","written":"write",
 "application":"apply","transferable":"transfer","deadline":"time","permission":"permit",
 "authorization":"authorize","authorisation":"authorize","prohibition":"prohibit","removal":"remove",
 "submission":"submit","submitting":"submit","submitted":"submit","found":"find",
 "refusal":"refuse","qualification":"qualify","inspection":"inspect","disclosure":"disclose",
 "injurious":"harm","portion":"part","provides":"provide","exportation":"export","importation":"import"}
def normal(w):
    if w.startswith("un") and len(w)>6 and w not in ("unless","united","understand","undertake","underlying"):
        w=w[2:]
    if w in ("invalid","inactive","ineligible"):
        w=w[2:]
    return stem(MORPH.get(w,w))

def fact_terms(s):
    return {normal(w) for w in terms(s) if w not in STOP and len(w)>1}

def factneg(s):
    return bool(NEG.search(s))

@lru_cache(maxsize=30000)
def force_features(text):
    w=terms(text)
    phrase=" "+" ".join(w)+" "
    aux=RULE.search(text)
    before=text[:aux.start()] if aux else ""
    after=text[aux.end():] if aux else ""
    neg=re.search(r"\b(?:no|nothing|never|neither|nobody|none|not)\b",before,re.I)
    out=[int((" "+f+" ") in phrase) for fam in FAMILIES for f in fam]
    out.extend(int(bool(test)) for test in [neg,NEG.search(before),NEG.search(after),
        re.match(r'\s*(?:not|never)\b',after,re.I),re.search(r'\bno\s+[^,.;]{1,80}$',before,re.I),
        re.match(r"\s*(?:no|nothing|neither)\b",text,re.I),re.search(r"\b(?:shall|may|must)\b.{0,24}\bnot\b",text,re.I),
        re.search(r"\bnot\b.{0,20}\b(?:required|obliged|necessary|obligated|mandatory)\b",text,re.I),
        re.search(r"\b(?:may|can)\b.{0,45}\b(?:not required|need not)\b",text,re.I)])
    out.extend(int(bool(aux and aux[0].lower()==word)) for word in FAMILIES[0])
    return out

def split_question(question):
    pieces=MARK.split(question.strip())
    facts=pieces[:-1]
    q=pieces[-1]
    m=re.search(r',\s+(?:so\s+)?(?=(?:how|what|which|may|can|must|does|is it)\b)',q,re.I)
    if m and not re.match(r"^(under (?:the|this)|for |within|in (?:this|these)|based on|according to)",q,re.I):
        facts.append(q[:m.start()])
        q=q[m.end():]
    return q,facts

def predicate(text):
    text=text.strip(' “”.\'"')
    m=COND.search(text)
    if not m:
        return text,"none",""
    key=m[1].lower()
    mode=("unless" if key.startswith(("unless","except")) else "only" if key.startswith("only") else "if")
    before=text[:m.start()].strip(" ,")
    rest=text[m.end():].strip(" ,")
    if not RULE.search(before):
        if "," not in rest:
            return text,"none",""
        cond,rule=rest.split(",",1)
        if not RULE.search(rule):
            return text,"none",""
        return rule.strip(),mode,cond
    if RULE.search(rest) and key=="where":
        return text,"none",""
    if re.search(r"\b(?:determine|ascertain|know|decide|notify|whether)\s*$",before,re.I):
        return text,"none",""
    return before,mode,rest

def similarity(a,b):
    if not a or not b:
        return [0]*6
    n=len(a&b)
    return [n/len(a),n/len(b),min(n/4,1),int(a<=b),int(b<=a),int(bool(n))]

def fact_features(cond,fact):
    a,b=fact_terms(cond),fact_terms(fact)
    ca,cb=set(terms(cond))-{"is","a","the","at","in","of","has","as","an","to"},set(terms(fact))
    return similarity(a,b)+similarity(ca,cb)+[
        int(factneg(cond)),int(factneg(fact)),int(factneg(fact)!=factneg(cond)),
        int(bool(UNSURE.search(fact))),int(bool(fact)),int(bool(cond)),int(bool(a-b)),
        int(bool(b-a)),min(len(a-b)/3,1),min(len(b-a)/3,1),
        int(bool(a & b) and cw(cond)[-1:]==cw(fact)[-1:]),
        int(bool(a & b) and (normal(terms(cond)[-1]) in b)),
        int(bool(re.search(r'\b(?:not|never) (?:issued|obtained|provided|received|valid)\b',fact,re.I)))]

@lru_cache(maxsize=60000)
def cw(text):
    return content(terms(text))

def context(passage,question):
    q,prefix=split_question(question)
    sentences=MARK.split(passage.strip())
    rules=[]
    facts=[(0,t) for t in prefix]
    for k,s in enumerate(sentences,1):
        # A second sentence can establish a condition or specify the current actor.
        if re.search(r"\b(?:cannot be determined|no conclusion can be drawn|unspecified for unlisted)\b",s,re.I):
            continue
        if (not RULE.search(s) and not re.search(r"\bexempt(?:ed)? from\b",s,re.I)) or (re.match(r"^(?:the (?:file|record|report|evidence)|it is (?:unclear|unknown))",s,re.I)
                                 and UNSURE.search(s)):
            facts.append((k,s))
            continue
        main,mode,cond=predicate(s)
        rules.append(dict(index=k,text=s,main=main,mode=mode,cond=cond))
    return q, sentences, rules, facts

def ngrams(v,k):
    return {tuple(v[j:j+k]) for j in range(len(v)-k+1)}

def align_features(main,q,other,facts):
    w=cw(main)
    z=cw(q)
    m=RULE.search(main)
    pre=cw(main[:m.start()]) if m else []
    post=cw(main[m.end():]) if m else []
    actor=set(pre[-4:])
    act=set(post[:5])
    u,v=set(w),set(z)
    others=set().union(*(set(cw(s)) for s in other))
    f=set().union(*(set(cw(s)) for s in facts))
    shared=len(u&v)
    alt=max((len(v&set(cw(s))) for s in other),default=0)
    a=[normal(t) for t in terms(main) if len(t)>2 and t not in STOP]
    b=[normal(t) for t in terms(q) if len(t)>2 and t not in STOP]
    short=lambda l:{x[:4] for x in l if len(x)>3}
    ga=lambda l:set().union(*(ngrams(x,4) for x in l))
    return (similarity(u,v)+similarity(u-others,v)+similarity(actor,v)+similarity(act,v)
        +similarity(ngrams(w,2),ngrams(z,2))+similarity(ngrams(w,3),ngrams(z,3))
        +similarity(set(a),set(b))+similarity(ga(w),ga(z))+similarity(short(w),short(z))
        +similarity(short(pre),short(z))+similarity(short(post),short(z))
        +similarity(v-u,f)+similarity(u-v,f)+similarity(v-u,others)
        +[min(len(w)/25,1),min(len(z)/12,1),min(len(v-u)/4,1),min(len(v)/6,1),
          min(shared/6,1),int(shared>alt),int(alt==shared),int(not other),
          int(bool(actor&v) and bool(act&v)),int(bool(pre and pre[-1] in v)),
          int(bool(post and post[0] in v)),int(bool(z and z[0] in u)),int(bool(z and z[-1] in u)),
          int(bool(pre and z and pre[-1]==z[0])),int(bool(post and z and post[0]==z[0])),
          int(bool(f)),int(bool(f&v)),int(bool(f&u)),int(any(UNSURE.search(t) for t in facts))])
