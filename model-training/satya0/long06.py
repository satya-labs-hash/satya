"""Replace the span network with a retrained, relative-clause-aware variant. Keep scope weights."""
import json,re,sys,random
from pathlib import Path
from functools import lru_cache
import numpy as np
from roles06 import scan,frame,keys,load,forward,comparison,sigmoid,check,digest,read
from fit06 import fit
from train04 import parse

@lru_cache(maxsize=2500)
def features(s):
    pos,x=scan(s)
    if not pos:return pos,x
    m=frame(s)[0]
    left=s[:m.start()]
    relative=re.search(r"\b(?:who|that|whose|which|serving|acting|having|employed|assigned|responsible|appointed|holding|eligible|specified|engaged)\b",left,re.I)
    during=re.match(r"^(?:Each|Every|This|Any)\s+(?:calendar |fiscal )?(?:year|week|month|day|quarter)\b,?\s*",s,re.I)
    embedded=re.search(r"\bby\s+([^,]+?)(?=\s+(?:for|on|at|under|in)\b|$)",left,re.I)
    additions=[]
    for a,b in pos:
        before=s[:a];after=s[b:]
        additions.append([bool(test) for test in (
           relative and a<relative.start(),relative and a>=relative.start() and b<=m.start(),
           relative and b<=m.start(),relative and "," in left[relative.start():] and b<=m.start(),
           relative and a<relative.start() and "," not in before,
           relative and a>=relative.start() and "," in before[relative.start():],
           during and a<during.end(),during and a>=during.end(),
           re.search(r"\b(?:consultation|approval|direction|consent|request|notice)\b",left,re.I),
           embedded and embedded.start(1)<=a<embedded.end(1),embedded,
           re.search(r"\b(?:after|during|when|until|where|if|in|for|as|on|upon)\b",left[:a],re.I),
           re.search(r"\b(?:appointment|application|payment|amount|decision|contribution|fee|rate|order|report|notice)\b",left,re.I),
           a>=m.end() and re.search(r"\bby\s+[^,]*$",before[m.end():],re.I),
           a>=m.end() and re.search(r"\b(?:under|such|as|at|in|within|during|for|according|from|on)\b",before[m.end():],re.I),
           re.match(r"\s+(?:who|that|which|of|shall|must|may)\b",after,re.I),
           re.search(r"\b(?:under|during|after|if|until|before|unless|except|when|including|in accordance)\b",before[m.end():],re.I),
           s[a:b].lower() in {"who","which","whose","that","serving","employed","currently","or"},
           bool(re.search(r"\b(?:or|and)\s*$",before,re.I)))])
    return pos,np.column_stack([x,np.asarray(additions,float)])

def generate(seed,n):
    rng=random.Random(seed)
    roles=["the auditor","a person","each agency","the head of the bureau","any member",
           "the chief executive","a deputy supervisor","the commissioner","the director of finance",
           "the assistant secretary","an officer","a board member","the trustee"]
    jobs=["grant","permit","license","declaration","claim","report","allowance","fund","certificate","assignment"]
    for i in range(n):
        h,b=rng.sample(roles,2)
        obj=rng.choice(jobs)
        m=rng.choice(["shall","must","may","may not","shall not"])
        ext=rng.choice([f"who has been granted the {obj}",f"who received the {obj} from {b}",
           f"that is preparing, examining, or revising a {obj}",f"who has filed an application for the {obj}",
           f"which handles the {obj} on behalf of {b}",f"appointed to administer the {obj}",
           f"serving a partial term on the board",f"having responsibility for the {obj}",
           f"whose {obj} has been approved",f"that has been selected by {b} to manage the {obj}"])
        if i%10<6:h=h+" "+ext
        if i%10==9:
            s=f"The amount paid by {h} for the benefit of {b} {m} be recorded in the {obj}."
        elif i%10==8:
            s=f"Each {rng.choice(['year','month','quarter','week'])} {h}, in consultation with {b}, {m} submit a {obj}."
        elif i%10==7:
            s=f"The {obj} {m} be approved by {h} in accordance with the instructions of {b}."
        else:
            prefix=rng.choice(["","","",f"After consultation with {b}, ",f"Under this subsection, ",f"If the {obj} is requested, "])
            s=f"{prefix}{h} {m} send the {obj} to {b}."
        k=s.index(h)
        s=s[:1].upper()+s[1:]
        yield dict(passage=s,holder=s[k:k+len(h)])

def train(rows):
    unique={r["passage"]:r["holder"] for r in rows}
    x=[];y=[]
    for s,h in unique.items():
        pos,mat=features(s)
        if not pos:continue
        a=s.index(h)
        x.extend(mat)
        y.extend(a<=i and j<=a+len(h) for i,j in pos)
    return fit(x,y,np.random.default_rng(77921),23)

def span(s,w):
    pos,x=features(s)
    if not pos:return ""
    v=forward(x,w).ravel()
    best=total=start=0
    ans=""
    for i,a in enumerate(v):
        if total<0:start=i;total=0
        total+=a
        if total>best and a>0:
            best=total;ans=s[pos[start][0]:pos[i][1]]
    return re.sub(r"^no\s+","",ans,flags=re.I) if best>=1.4 else ""

def load_c(root):
    path=root/"satya06c"
    info=read(path/"training.json")
    check(digest(path/"long.npz")==info["weights"] and digest(Path(__file__))==info["training_code"],"0.6c drift")
    model=load(root)
    with np.load(path/"long.npz",allow_pickle=False) as f:model["long"]=[f["arr_"+str(i)] for i in range(4)]
    return model
def main(root):
    d=root/"satya06c";d.mkdir(exist_ok=True)
    data=list(generate(654732,940))
    trainset=parse(root/"satya06/train.jsonl")
    valid={r["passage"]:r["holder"] for r in parse(root/"satya06/valid.jsonl")}
    check(not set(valid)&{r["passage"] for r in data+trainset},"Repeated validation text")
    w=train(trainset+data)
    weights=d/"long.npz"
    if weights.exists():
        with np.load(weights,allow_pickle=False) as f:
            check(all(np.array_equal(u,f["arr_"+str(i)]) for i,u in enumerate(w)),"Numerical drift")
        load_c(root)
        print("Exact retraining match");return
    np.savez(weights,*w)
    (d/"modifiers.jsonl").write_text("".join(json.dumps(t)+"\n" for t in data))
    log=dict(training_code=digest(Path(__file__)),weights=digest(weights),additional_unique=len({r["passage"] for r in data}),
        train_unique=len({r["passage"] for r in data+trainset}),parameters=sum(p.size for p in w),
        n=len(valid),exact=sum(span(s,w)==h for s,h in valid.items()))
    print(log)
    (d/"training.json").write_text(json.dumps(log,indent=2))
if __name__=="__main__":main(Path(sys.argv[1]))
