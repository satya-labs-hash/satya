"""Second pass: outcome depends on the act in the question, not just modal words.
All automatically extracted supervision here is weak, and limited to training.
"""
from pathlib import Path
import sys,json,re,random
from collections import Counter
import numpy as np
from cases01 import digest,LABELS
from language05 import terms,cw,normal,force_features,similarity,split_question,MARK
from train04 import make,update,parse
from binding04 import forward

P,B,D,U=LABELS
INTERPRET=r"\b(?:read(?:ing)?|constru\w*|interpret\w*|deem\w*|tak(?:e|ing)|treat(?:ing)?|consider(?:ing)?|imply\w*|infe(?:r|rring)|regard\w*|rely\w*|understand\w*|conclud\w*|view\w*|invok\w*|using (?:this|the) (?:provision|act|chapter|section))\b"
IMPOSE=r"\b(?:requiring|require|compelling|compel|forcing|imposing|impose|demanding|insist\w*|mandating|obliging|making .{0,45} mandatory)\b"
RIGHT=r"\bshall (?:also )?have (?:a |the )?(?:right|authority|remedy|power|discretion)\b"
WAIVER=r"\b(?:shall not be required|(?:is|are) not required|need not|(?:is|are) exempt from|no [^.;]{1,60} (?:is|shall be) required)\b"
NEG=r"\b(?:shall (?:in no (?:event|case)|not|never)|must (?:not|never)|may not|unlawful|prohibited|forbidden|barred|no [^.;]{1,85} (?:may|shall)|shall have no authority)\b"
LIMIT=r"\b(?:nothing (?:contained )?in|no provision of|shall not be (?:deemed|construed|interpreted|considered))\b"
def signals(s,q):
    s=s.casefold()
    q=q.casefold()
    return [int(bool(re.search(p,s))) for p in [LIMIT,WAIVER,RIGHT,NEG,
        r'\bshall\b',r'\bmay\b',r'\b(?:no|not|never|nothing)\b',r'\b(?:grants?|entitled|authorized)\b',
        r'\b(?:except|unless|if|when|subject to|without)\b',r'\b(?:interpreted|construed|deemed|imply)\b',
        r'\bno [^.;]{1,70} (?:is|shall be) required\b',r'\bshall have no authority\b']
        ]+[int(bool(re.search(p,q))) for p in [INTERPRET,IMPOSE,r'\b(?:may|can|must)\b',r'\b(?:independent\w*|as|by itself)\b']]
def feats(s,q):
    h=signals(s,q)
    w=set(cw(s))
    z=set(cw(q))
    a={normal(t) for t in terms(s) if len(t)>3}
    b={normal(t) for t in terms(q) if len(t)>3}
    return h+[h[i]*h[j] for i in range(4) for j in (12,13)]+similarity(w,z)+similarity(a,b)

def tasks(s,kind,rng):
    q=rng.choice(["How does the text treat {}?","What is the status of {}?", "How is {} treated?",
                  "What follows concerning {}?", "What does the law say about {}?"])
    # Compose brief topic descriptions from the passage, never an answer token.
    words=[t for t in terms(s) if len(t)>3 and not re.match(
        r'^(?:shall|nothing|section|subsection|this|that|authority|order|chapter|require|under|would|paragraph|title|provision|part|duty|without|permitted|right|must|such)',t)]
    rng.shuffle(words)
    topic=" ".join(words[:rng.randint(2,6)])
    if rng.random()<.65:
        topic=rng.choice(["taking the corresponding action with respect to ",
               "the named entity independently carrying out the described activity concerning ",
               "the stated public body exercising its discretion on "])+topic
    if kind=="limit":
        yield q.format(rng.choice(["interpreting the clause as","reading this section as",
             "construing the statute as","taking the statute as","implying","using this section as",
             "treating this provision as","deeming the paragraph to be"])+" a basis for "+topic),B
        yield q.format("independently performing the underlying act of "+topic),U
    elif kind=="waiver":
        yield q.format(rng.choice(["requiring","compelling","demanding","imposing","insisting on","mandating"])+" "+topic),B
        yield q.format("voluntarily performing "+topic),U
    else:
        yield q.format("taking the action concerning "+topic),dict(right=P,ban=B,permission=P,duty=D)[kind]
    yield q.format(rng.choice(["drafting an unrelated budget","issuing bus tickets","employing a gardener",
                               "writing a new handbook","conducting an unrelated vote"])),U
    # Retain the same modal construction with different word overlap.
    if kind in ("ban","duty","right","permission"):
        yield q.format(" ".join(words[:rng.randint(2,7)])),dict(right=P,ban=B,permission=P,duty=D)[kind]

def gather(root):
    path=root/"satya0-v1/data"
    existing={s for k in ('train','valid') for s in parse(root/f"satya05/{k}.jsonl")
              for s in s.get("sections",[])}
    held="\n".join(r["text"].lower() for split in ("test","valid") for r in parse(path/(split+".jsonl")))
    seen=set()
    quota=Counter()
    examples=[]
    docs=parse(path/"train.jsonl")
    rng=random.Random(9131)
    rng.shuffle(docs)
    for doc in docs:
        sec=doc["section"]
        if sec in existing:
            continue
        for s in MARK.split(doc["text"]):
            lo=s.lower()
            if (not 7<=len(terms(s))<=95 or lo in seen or lo in held or not s.endswith(".")
                or s.startswith("§") or "— (" in s):
                continue
            # These labels describe the modal construction only. Not an opinion about legal effect.
            if re.search(LIMIT,lo) and "shall" in lo:
                kind="limit"
            elif re.search(WAIVER,lo):
                kind="waiver"
            elif re.search(RIGHT,lo):
                kind="right"
            elif re.search(NEG,lo) and not re.search(r"\b(?:not later|not less|not more|not apply|not earlier|notwithstanding|shall not prevent|except|unless|shall not affect)\b",lo):
                kind="ban"
            elif re.search(r"\bmay\b",lo) and not re.search(r"\b(?:no|not|shall|if|unless|nothing|except)\b",lo):
                kind="permission"
            elif re.search(r"\bshall\b",lo) and not re.search(r"\b(?:no|never|not|may|if|unless|nothing|except)\b",lo):
                kind="duty"
            else:
                continue
            if quota[kind]>=170:
                continue
            seen.add(lo)
            quota[kind]+=1
            examples.append(dict(section=sec,text=s,kind=kind))
    sections=sorted({x["section"] for x in examples})
    rng.shuffle(sections)
    val=set(sections[::6])
    for row in examples:
        row["split"]="valid" if row["section"] in val else "train"
        row["probes"]=list(tasks(row["text"],row["kind"],rng))
    return examples

def train(root):
    dest=root/"satya05b"
    dest.mkdir(exist_ok=True)
    dataset=gather(root)
    report={}
    datafile=dest/"weak.jsonl"
    datafile.write_text("".join(json.dumps(r)+"\n" for r in dataset))
    data={}
    for split in ("train","valid"):
        subset=[r for r in dataset if r["split"]==split]
        pairs=[(feats(row["text"],q),LABELS.index(y)) for row in subset for q,y in row["probes"]]
        for v in subset:
            if v["kind"] in ("waiver","right"):
                pairs.extend([(feats(v["text"],q),LABELS.index(y)) for q,y in v["probes"]]*3)
        data[split]=np.array([x for x,y in pairs],float),np.array([y for x,y in pairs])
        report[split]=dict(n=len(subset),sections=len(set(r["section"] for r in subset)),
                           counts=Counter(r["kind"] for r in subset))
    rng=np.random.default_rng(8221)
    x,y=data["train"]
    a,b=data["valid"]
    net=make(x.shape[1],4,rng)
    best=None
    step=0
    for i in range(30):
        order=rng.permutation(len(x))
        for j in range(0,len(x),64):
            ii=order[j:j+64]
            step+=1
            update(net,x[ii],np.eye(4)[y[ii]],step,.005)
        z=forward(a,net[0])
        z-=z.max(1,keepdims=True)
        loss=float((np.log(np.exp(z).sum(1))-z[np.arange(len(b)),b]).mean())
        if best is None or loss<best[0]:
            best=(loss,i+1,[w.copy() for w in net[0]])
    np.savez(dest/"focus.npz",*best[2])
    report.update(epoch=best[1],parameters=sum(w.size for w in best[2]),source=digest(Path(__file__)),
                  data=digest(datafile),weights=digest(dest/"focus.npz"))
    (dest/"training.json").write_text(json.dumps(report,indent=2))
    print(report)

if __name__=="__main__":
    train(Path(sys.argv[1]))
