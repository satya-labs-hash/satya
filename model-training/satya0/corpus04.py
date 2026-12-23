"""Training-only combinations. Every query has a set of supporting sentences or no match."""
from pathlib import Path
import sys,json,random,itertools,re
from collections import Counter
from cases01 import LABELS,digest
from corpus03 import gerund,cap

NAMES=("Fenix Inez Alton Zeland Mirel Varden Lexa Lana Fintan Kelsey Benton Orion Ruben Selby Tansy Tula Doran Hale Walton Ilyan Robin Carly Hugo Marina Loreto Aster Arlen Tessa","Yvonna Solven Jamil Corvus Malia Denver Calista Armand Dunley Teagan Wystan")
TITLE=("agency officer bureau board station shop division office watch team guard association director secretary manager tenant agent archivist governor clerk collector payer broker operator registrar researcher auditor","curator service council reviewer marshal assessor principal senator producer provider merchant")
MOD=("port junior interim west regional day field chief associate central senior local city contract district","coastal finance emergency mountain rail interim rural technical")
ACT=("approve retain publish inspect sell send grant transfer read sign cancel verify record order review amend store withdraw certify index copy print request obtain display destroy file release assign disclose audit examine circulate photograph deliver distribute return remove","translate monitor challenge check seal process archive accept post renew prepare compare register present obtain classify transport reject")
THING=("amended proposal|deposit slip|delivery schedule|compliance report|building plan|provisional payment|test record|printed summary|signed contract|bill|original notice|contact list|hearing minutes|filing receipt|patent application|stock certificate|insurance policy|bank statement|permit|repair order","payment book|bridge map|student file|farm register|customs form|medical report|gate pass|summary judgment|collection ledger|license request")
# Outcome words are learned from supervised sentences. This grammar is only for training.
FORMS=[
 ("{a} may {v}","{a} may not {v}","{a} shall {v}"),
 ("{a} can {v}","{a} cannot {v}","{a} must {v}"),
 ("{a} is authorized to {v}","{a} must not {v}","{a} is required to {v}"),
 ("{a} is permitted to {v}","{a} is not permitted to {v}","{a} is obliged to {v}"),
 ("{a} is free to {v}","{a} shall not {v}","{a} is under a duty to {v}"),
 ("{a} is allowed to {v}","{a} is forbidden to {v}","{a} is obligated to {v}"),
 ("{a} has permission to {v}","{a} has no permission to {v}","{a} has a duty to {v}"),
 ("{a} has the right to {v}","{a} has no right to {v}","{a} has an obligation to {v}"),
 ("{a} is entitled to {v}","{a} is prohibited from {g}","{a} is bound to {v}"),
 ("{a} has the option to {v}","{a} is barred from {g}","{a} has a binding obligation to {v}"),
 ("it is permissible for {a} to {v}","it is impermissible for {a} to {v}","it is mandatory for {a} to {v}"),
 ("{a} may at its discretion {v}","{a} must never {v}","{a} needs to {v}"),
 ("the order empowers {a} to {v}","the order expressly forbids {a} to {v}","the order obliges {a} to {v}"),
 ("the law permits {a} to {v}","the law prohibits {a} from {g}","the law requires {a} to {v}"),
 ("the agency allows {a} to {v}","the agency forbids {a} to {v}","the agency directs {a} to {v}"),
 ("{a} is empowered to {v}","{a} is not allowed to {v}","{a} has to {v}"),
 ("{a} has discretion to {v}","{a} is barred from acting to {v}","{a} is compelled to {v}"),
 ("for {a}, {g} is optional","for {a}, {g} is forbidden","for {a}, {g} is compulsory"),
 ("{g} is permitted for {a}","{g} is prohibited for {a}","{g} is required of {a}"),
 ("{o} may be {p} by {a}","{o} may not be {p} by {a}","{o} must be {p} by {a}"),
 ("the law grants {a} permission to {v}","the law denies {a} permission to {v}","the law imposes a duty on {a} to {v}"),
 ("{a} is at liberty to {v}","{a} is not authorized to {v}","{a} is mandated to {v}"),
 ("{a} may choose to {v}","{a} is forbidden from {g}","{a} is to {v}"),
 ("it is lawful for {a} to {v}","it is unlawful for {a} to {v}","{a} is responsible for {g}"),
]
LEADS=["","","","Under this rule, ","By order of the director, ","The policy states that ",
       "The notice provides that ","For the record, ","In this district, ","The instructions say that "]
ASK=["May {a} {v}?","What is the status of {a} {g}?","How does this text treat {a} wishing to {v}?",
     "What does this rule say about {a} {g}?","Is {a} allowed to {v}?","Does {a} have a duty or permission to {v}?",
     "What status applies to {g} by {a}?","Can {a} {v} under the policy?",
     "For {a}, how does the ordinance classify {g}?","How should a request by {a} to {v} be treated?",
     "What is the classification for {a} to {v}?","Does this paragraph permit or prohibit {a} {g}?",
     "Does the notice determine if {a} can {v}?","What is the effect of this text on {a}'s decision to {v}?",
     "Which rule governs whether {a} may {v}?","What follows for {a} proposing to {v}?",
     "How does the wording address {a} deciding whether to {v}?","Under these provisions, how is {a} {g} treated?"]
SHORT=["Which rule applies to {a}?","How is the request by {a} classified?","What applies to {a}?"]
def parts(a,v):
    verb,obj=v.split(" ",1)
    past={"send":"sent","sell":"sold","read":"read","withdraw":"withdrawn","copy":"copied",
          "verify":"verified","certify":"certified","file":"filed","store":"stored","grant":"granted",
          "transfer":"transferred","submit":"submitted","classify":"classified"}
    return dict(a=a,v=v,g=gerund(v),o=obj,p=past.get(verb,verb+("d" if verb.endswith("e") else "ed")))

def synthetic(rng,i,s):
    names=rng.sample(NAMES[s].split(),4)
    last=rng.sample(TITLE[s].split(),4)
    mods=rng.sample(MOD[s].split(),4)
    style=rng.randrange(6)
    who=[(a,a+" "+b.title(),a+" "+last[0].title(),"the "+b,
          "the "+c+" "+last[0],"the "+mods[0]+" "+b)[style] for a,b,c in zip(names,last,mods)]
    verbs=rng.sample(ACT[s].split(),4)
    objs=rng.sample(THING[s].split("|"),4)
    style=rng.randrange(3)
    what=[(verbs[0] if style==0 else v)+" the "+(objs[0] if style==1 else o)
          for v,o in zip(verbs,objs)]
    kind=i%8
    triples=[[(0,0),(1,0),(2,0)],[(0,0),(0,1),(0,2)],[(0,0),(1,1),(2,2)],
             [(0,0),(0,1),(1,0),(1,1)],[(0,0),(1,0),(1,1)],[(0,0),(1,0),(0,0)],
             [(0,0),(1,1),(0,0),(2,0)],[(0,0),(1,0)]][kind]
    a,b,c=rng.sample(range(3),3)
    ys=[a,b,c,rng.randrange(3)]
    if kind==6:
        ys[2]=a
    rules=[(u,v,y) for (u,v),y in zip(triples,ys)]
    if i%3==0 or kind==7:
        rules.append((3,-1,-1))
    rng.shuffle(rules)
    clauses=[]
    for u,v,y in rules:
        if y<0:
            text=rng.choice(["The agenda mentions {}.","The record was delivered to {}.",
                             "{} attended the meeting.","A copy went to {}."]).format(who[u])
        else:
            f=rng.choice(FORMS)
            text=rng.choice(LEADS)+f[y].format(**parts(who[u],what[v]))+"."
        clauses.append(cap(text))
    passage=" ".join(clauses)
    pairs=list(dict.fromkeys(triples))
    missing=[p for p in itertools.product(range(3),range(3)) if p not in pairs]
    rng.shuffle(pairs)
    if kind==0 or kind==7:
        missing=[(3,0),(1,1)]
    if kind==1:
        missing=[(0,3)]
    if kind==4:
        missing=[(0,1)]
    rng.shuffle(missing)
    chosen=(pairs+missing)[:4]
    if kind==2:
        chosen=pairs[:2]+missing[:2]
    rng.shuffle(chosen)
    for p in chosen:
        u,v=p
        source=[j+1 for j,z in enumerate(rules) if z[:2]==p]
        opinions={rules[j-1][2] for j in source}
        outcome=LABELS[next(iter(opinions))] if len(opinions)==1 else "unknown"
        form=rng.choice(SHORT if kind in (0,7) and v==0 and rng.random()<.35 else ASK)
        q=cap(form.format(**parts(who[u],what[v])))
        yield dict(id=f"synthetic-{s}-{i}",category=["actors","actions","cross","matrix","hole","conflict","double","mention"][kind],
                   passage=passage,question=q,label=outcome,sources=source,
                   local=[LABELS[y] if j+1 in source else "unknown" for j,(_,_,y) in enumerate(rules)])

def law_rows(root,s,rng,n):
    from corpus03c import get_seeds
    items=[r for r in get_seeds(root)[("train","valid")[s]] if not re.search(r'[?!.]\s',r["quote"]) and r["quote"].endswith(".")]
    for i in range(n):
        r,t=rng.sample(items,2)
        if r["who"]==t["who"] or r["section"]==t["section"]:
            continue
        # The qualification travels with the question. Never treat absent facts as established.
        j=rng.randrange(2)
        rule=[r,t][j]
        fact=rule.get("fact","All specified conditions are met")
        fact=fact.strip().rstrip(".").replace(". ",", and ")
        text=r["quote"]+" "+t["quote"]
        for k in range(2):
            phrase=rule["yes"] if k==0 else rule["who"]+" "+gerund(rule["action"])
            q=cap(fact)+", so "+rng.choice(["what does the law say about {}?","how is {} treated?",
                        "what is established regarding {}?"]).format(phrase)
            local=["unknown","unknown"]
            local[j]=rule["label"]
            yield dict(id=f"stat-{s}-{i}",category="statute",passage=text,question=q,label=rule["label"],
                       sources=[j+1],local=local,sections=[r["section"],t["section"]])

def generate(root):
    from tokenizers import Tokenizer
    tok=Tokenizer.from_file(str(root/"satya03c/data/tokenizer.json"))
    dest=root/"satya04/data"
    dest.mkdir(exist_ok=True,parents=True)
    seen=set()
    cfg={}
    for split,s,num in [("train",0,2048),("valid",1,256)]:
        rng=random.Random(4091+s)
        rows=[r for i in range(num) for r in synthetic(rng,i,s)]
        for r in law_rows(root,s,rng,num//4):
            key=(r["passage"],r["question"])
            if key not in seen and len(tok.encode(" ".join(key)).ids)<235:
                rows.append(r)
                seen.add(key)
        for r in rows[:4*num]:
            key=(r["passage"],r["question"])
            assert key not in seen
            seen.add(key)
        file=dest/(split+".jsonl")
        encoded=tok.encode_batch([r["passage"]+" "+r["question"] for r in rows])
        assert max(len(e.ids) for e in encoded)<248
        contents="".join(json.dumps(r)+"\n" for r in rows)
        if file.exists() and file.read_text()!=contents:
            raise ValueError("Unexpected prior data")
        file.write_text(contents)
        cfg[split]=dict(count=len(rows),labels=Counter(r["label"] for r in rows),sha256=digest(file),
                        clauses=sum(len(r["local"]) for r in rows),statutes=len(rows)-4*num)
    cfg["code"]=digest(Path(__file__))
    (dest/"manifest.json").write_text(json.dumps(cfg,indent=2)+"\n")
    print(cfg)


def rows(root,split):
    p=root/"satya04/data"
    meta=json.loads((p/"manifest.json").read_text())
    f=p/(split+".jsonl")
    if meta[split]["sha256"]!=digest(f) or meta["code"]!=digest(Path(__file__)):
        raise ValueError("Input data changed")
    return list(map(json.loads,f.read_text().splitlines()))


if __name__=="__main__":
    generate(Path(sys.argv[1]))
