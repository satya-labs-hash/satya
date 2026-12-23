"""Local span extraction and actor/recipient verification. No source identifiers or test metadata."""
import re
from functools import lru_cache
import numpy as np
from language05 import terms,normal,split_question
from binding04 import forward
from cases01 import digest
from check01 import read,check
from pathlib import Path

MODAL=re.compile(r'\b(?:may|must|shall|can(?:not)?|(?:is|are|was|were) (?:not )?(?:entitled|allowed|authorized|prohibited|obligated|permitted|forbidden|required|barred|empowered|to)|(?:has|have) (?:a |the )?(?:right|authority|duty|power|discretion|obligation|to))\b',re.I)
WORD=re.compile(r"[\w]+(?:[-'’]\w+)*")
DET=set("the this those a an each any all no every such these that said both another its their our".split())
INTRO=set("with on in after before during for from under at subject if except when whenever notwithstanding following upon pursuant as unless within without by".split())
GROUPS=[DET,INTRO,{"of"},{"and","or"},{"by"},{"no"},{"who","whose","where","which","that"},
        {"for","to","from","in","at","as","with","under","on","than","if","unless","within","during","after","before","when","without"},
        {"in","and","after","with","upon","following","through","subject"},
        {"is","are","was","be","been","being","has","have","there","it"},
        {"not","never","only","also","then","hereby","further","so"},
        {"request","consent","consultation","approval","notice","concurrence","accordance","direction","advice"},
        {"may","must","shall","can","cannot"}]

def frame(s):
    m=MODAL.search(s)
    if not m:return None
    passive=re.match(r'\s*(?:(?:not|never|then|also|only|either|otherwise|thereafter|normally)\s+)*be\b',s[m.end():],re.I)
    after=s[m.end():]
    by=re.search(r'\bby\s+',after,re.I) if passive else None
    if by and (re.search(r'\b(?:shall|may|must|unless|if|when|under|with|for|to|until|after|before)\b|[,;]',after[:by.start()],re.I)
               or re.match(r'(?:(?:a|an|the)\s+)?(?:majority|unanimous|written|vote|mail|means|order|regulation|law|rule|agreement|hand|notice)\b',after[by.end():],re.I)):
        by=None
    return m, bool(passive),m.end()+by.end() if by else -1

@lru_cache(maxsize=4096)
def scan(s):
    z=frame(s)
    if not z:return (),()
    cue,passive,by=z
    ww=list(WORD.finditer(s))
    w=[m[0].lower() for m in ww]
    pivot=sum(m.start()<cue.start() for m in ww)
    start=sum(m.start()<by for m in ww)
    out=[]
    for i,m in enumerate(ww):
        a=m.start()
        b=m.end()
        between=s[min(cue.start(),b):max(cue.start(),a)]
        pre=s[:a]
        d=i-pivot
        db=i-start
        commas=between.count(",")
        x=[i==0,i==1,i<3,i<5,min(i/10,1),d<0,d==-1,d==-2,d>=0,d< -5,
           min(1,abs(d)/10),passive,by!=-1,by!=-1 and a>=by,by!=-1 and db==0,
           by!=-1 and db>=0 and db<=4,by!=-1 and db>=0 and "," not in s[by:a],
           commas==0,commas==1,commas>1,"," in pre,pre.count(",")==1,
           pre.rstrip().endswith(","),s[b:].lstrip().startswith(","),
           w[0] in INTRO, w[0] in DET, w[0]=="no",m[0][0].isupper(),m[0].isdigit(),
           w[i].endswith("ing"),w[i].endswith("ed"),
           bool(re.search(r'\b(?:of|who|that|for|to|at|with|within|unless|or)\b',between,re.I)),
           bool(re.search(r'\b(?:by|from|to|for|at|with|after|that|under|if|unless|within)\b|,',s[by:a],re.I)) if by!=-1 else False,
           bool(re.search(r'\b(?:after|following|upon|with|by|on|for|in)\b',pre.rsplit(",",1)[-1],re.I))]
        for j in (i-1,i,i+1):
            x+=[0<=j<len(w) and w[j] in g for g in GROUPS]
        out.append(x)
    return tuple((m.start(),m.end()) for m in ww),np.array(out,dtype=float)

def locate(s,weights):
    spans,x=scan(s)
    if not spans:return ""
    logits=forward(x,weights).ravel()
    # Maximise total log odds of one contiguous span against the all-outside path.
    best=total=left=0
    bounds=None
    for i,v in enumerate(logits):
        if total<0:total=0;left=i
        total+=v
        if total>best and v>0:
            best=total
            bounds=spans[left][0],spans[i][1]
    if not bounds or best<1.4:return ""
    # "No" expresses modality, not part of the entity name.
    return re.sub(r"^no\s+","",s[slice(*bounds)],flags=re.I)

ALIAS={'sold':'sell','sale':'sell','furnishing':'provide','furnish':'provide','furnished':'provide',
       'reviewable':'review','criminality':'crime','made':'make','specifically':'specific',
       'individual':'person','determination':'determine','paid':'pay','written':'write','given':'give',
       'taken':'take','taking':'take','notification':'notify','submission':'submit','filing':'file',
       'setting':'set','issued':'issue','issuance':'issue','authorisation':'authorize'}
def norm(w):
    return normal(ALIAS.get(w,w))
def keys(text):
    return [norm(w) for w in terms(text) if w not in DET|{"of","s","and","it","there","here","to"}]

LEAD=re.compile(r"\b(?:say about|about|concerning|regarding|status of|status attaches to|apply to|applies to|treat|classify|address|characterize|what follows for|how (?:is|are)|how (?:does|would) (?:this|the) \w+ (?:view|handle|regard|describe)|may|can|must|shall)\s+",re.I)
END=re.compile(r'\s+(?:treated|classified|under (?:this|the) (?:rule|text|provision|sentence)|here)\b.*$',re.I)
def focus(q):
    m=LEAD.search(q)
    if m and m[0].strip().lower()=="can" and "be said about" in q:
        m=LEAD.search(q,m.end())
    return END.sub("",(q[m.end():] if m else q).strip(" ?."))
def gerund(w):
    return w.endswith("ing") and len(w)>4 and w not in {
        "hearing","proceeding","meeting","ruling","building","training","working","reporting","accounting","funding","housing","banking","licensing","auditing","processing","printing","recording","purchasing","inspecting"}
def parse_actor(q,s):
    f=focus(q)
    f=re.sub(r"^(?:what is the (?:position|ruling) on|the decision of)\s+","",f,flags=re.I)
    f=re.sub(r"^(?:whether\s+)?(.+?)\s+(?:can|must|may|shall)\s+",r"\1 ",f,flags=re.I)
    acts={norm(w) for w in terms(s)}
    if re.match(r"^(may|can|must|shall)\b",q,re.I) and frame(s):
        verbs=keys(s[frame(s)[0].end():])
        for m in list(WORD.finditer(f))[1:]:
            if norm(m[0].lower()) in verbs[:3] and m[0].lower() not in DET|{"of","be","in","to"}:
                return f[:m.start()].strip(),f[m.start():]
    for m in WORD.finditer(f):
        w=m[0].lower()
        if gerund(w) or (w.endswith("ing") and norm(w) in acts and re.search(r'\b(?:may|shall|must|can)\s+(?:not\s+)?'+re.escape(w[:-3])+r'e?\b',s,re.I)):
            if m.start()==0: return "",f
            actor=re.sub(r"\b\w+ly\s*$","",f[:m.start()].strip(),flags=re.I).strip()
            if re.match(r"\s+by\s+",f[m.end():],re.I):
                return "",f
            return actor,f[m.start():]
    return "",f

def overlap(a,b):
    n=len(a&b)
    return [bool(n),n/max(1,len(a)),n/max(1,len(b)),a<=b,b<=a,a==b,min(n/4,1)]

def comparison(s,q,h):
    a,act=parse_actor(q,s)
    m=frame(s)
    subject=keys(h)
    asked=keys(a)
    wanted=keys(act)
    left=set(subject); right=set(asked)
    other=set(keys(s.replace(h," ",1))) if h else set(keys(s))
    attrs=set(wanted)
    body=set(keys(s))
    negative=bool(re.search(r"\b(?:not|outside|other than|independent of|different from|unrelated to|distinct from|separate from|instead of|except|neither|rather than)\b",a,re.I))
    near=bool(subject and asked and (subject[:1]==asked[:1] or subject[-1:]==asked[-1:]))
    # Test the target of the relation separately. A named recipient is not necessarily an actor.
    rel=[]
    indirect=re.match(r'(?:informing|notifying|giving|paying|telling|advising|inviting|contacting)\s+(?:an?|the|any|each)\s+(\w+)',act,re.I)
    if indirect and norm(indirect[1].lower()) not in body:
        rel.append(-1)
    for k in ("to","from"):
        for t in re.finditer(r'\b'+k+r'\s+((?:an?|the|each|that|this|any|such|every)\s+[^?,;.]+)',act,re.I):
            end=re.split(r'\b(?:under|during|after|before|when|within|for|as|in|with|that|who|which|on|by|at|it)\b',t[1],1,flags=re.I)[0]
            token=keys(end)
            if not token:continue
            options=re.split(r'\b'+k+r'\b',s,flags=re.I)[1:]
            if not options or any(re.match(r"\s+any (?:person|individual)\b",p,re.I) for p in options):continue
            matches=[keys(chunk) for chunk in options]
            if any(token[:min(2,len(token))]==s2[:min(2,len(token))] for s2 in matches):
                rel.append(1)
            elif token[0] not in body:
                rel.append(-1)
    negtarget=bool(re.search(r'\b(?:to|from|with)\b.*\b(?:is|are|was) not\b',act,re.I))
    x=overlap(left,right)+overlap(left,set(keys(focus(q))))+overlap(right,other)+overlap(attrs,body)+[
        bool(left),bool(right),near,subject==asked,subject[:1]==asked[:1],subject[-1:]==asked[-1:],
        negative,negtarget,1 in rel,-1 in rel, bool(m and m[1]),bool(m and m[2]>=0),
        len(asked)>len(subject),len(asked)<len(subject), len(left-right)>0,
        bool(wanted and wanted[0] in body),bool(right-body),bool(right and right<=other),bool(right and not (left&right)),
        bool(right and left<right),bool(left and right<left),bool(left and left<=attrs),
        len(right-body)/max(len(right),1),len(attrs-body)/max(len(attrs),1),
        -1 in rel and not negative, left==right and -1 not in rel and not negtarget]
    return np.asarray(x,float),dict(actor=a,action=act,holder=h,excluded=negative or negtarget,
           target_diff=-1 in rel,actor_same=bool(left and left==right),actor_diff=bool(left and right and left!=right),
           overlap=len(body&attrs)/max(len(attrs),1),verb=bool(wanted and wanted[0] in body))
def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-50,50)))
def inspect(s,q,model):
    h=locate(s,model["span"])
    x,detail=comparison(s,q,h)
    return dict(**detail,support=float(sigmoid(forward(x,model["scope"]))[0]))

def load(root):
    path=root/"satya06"
    log=read(path/"training.json")
    check(digest(path/"roles.npz")==log["weights"],"Changed 0.6 weights")
    for k,v in log["files"].items():
        check(digest(Path(__file__).with_name(k))==v,k+" changed")
    with np.load(path/"roles.npz",allow_pickle=False) as f:
        return {k:[f[k+str(i)] for i in range(4)] for k in ("span","scope")}
