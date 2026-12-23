"""Supervise three different decisions. Only train-split statutes and generated policies here."""
import json
import random
import re
from collections import Counter
from pathlib import Path
from cases01 import LABELS, digest
from corpus03 import gerund, cap, OTHER, PERSON
from corpus03c import get_seeds
from route04 import MARK

P, B, D, U = LABELS
# A disavowal of a duty or ban alone is deliberately insufficient.
FORMS = {
 P: ["may","is authorized to","may but need not","has the option to","may, but is not required to,",
     "is free to","is permitted to","can","has discretion to","has the right to","is allowed to",
     "is empowered to","may at its discretion","is entitled to","may elect to","may choose to"],
 B: ["may not","must not","shall not","cannot","is forbidden to","shall never","is not allowed to",
     "may in no case","is not permitted to","is not authorized to","must never","is prohibited from"],
 D: ["must","shall","is required to","has a duty to","has to","is under an obligation to","is obligated to",
     "shall without delay","is obliged to","is mandated to","is bound to"],
 U: ["need not","is not required to","is under no obligation to","is not obligated to","does not have to",
     "has no duty to","is not obliged to","is not prohibited from","is not forbidden to"]
}
FAMILIES = {
 "train": ["a permit","a license","an exemption","a waiver","a receipt","a warrant","a certificate",
           "written approval","written consent","the authorization","a contract","the signature","a valid pass"],
 "valid": ["a badge","a visa","an order","a ticket","a referral","a seal"]
}
SITUATIONS = {
 "train": ["the record is sealed","the filing is complete","the license is active","the charge is paid",
           "the notice was received","the account is closed","the permit has expired","the form was signed"],
 "valid": ["the building is occupied","the payment was confirmed","the signal is visible","the permit is valid"]
}

def clause(rng,person,act,label):
    v=rng.choice(FORMS[label])
    return person+" "+v+" "+(gerund(act) if v.endswith(" from") else act)

def query(rng,a,v):
    phrase=a+" "+gerund(v)
    return rng.choice(["How is {} treated?","What follows for {}?","How does this text classify {}?",
                      "What does this provision say about {}?","Which status applies to {}?"]).format(phrase)

def generated(split,n,seed):
    rng=random.Random(seed)
    for i in range(n):
        a,b=rng.sample(PERSON[split],2)
        act,alt=rng.sample(OTHER[split],2)
        typ=i%10
        y=rng.choice(LABELS[:3])
        fact_id=rng.randrange(4)
        doc,extra=rng.sample(FAMILIES[split],2)
        cond=a+" has "+doc
        pos=rng.choice([cond,a+" holds "+doc,doc+" was issued to "+a])
        neg=rng.choice([a+" does not have "+doc,a+" lacks "+doc,doc+" is absent"])
        if rng.random()<.35:
            cond=rng.choice(SITUATIONS[split])
            pos=cond
            neg=re.sub(r'\b(is|was|has)\b',r'\1 not',cond)
        fact=[pos,neg,"the record is silent about whether "+cond, a+" has "+extra][fact_id]
        state=fact_id if fact_id<2 else 2
        other=clause(rng,b,alt,rng.choice(LABELS[:3]))
        main=clause(rng,a,act,y)
        mode="if"
        if typ==0:
            main="if "+cond+", "+main
        elif typ==1:
            main+=" when "+cond
        elif typ==2:
            mode="unless"
            main+=" unless "+cond
        elif typ==3:
            mode="unless"
            main="unless "+cond+", "+main
        elif typ==4:
            mode="only"
            main=a+" may "+act+" only if "+cond
            y=P
        elif typ==5:
            mode="if"
            main+=" if "+cond
            other=a+" must "+alt
        elif typ==6:
            mode="unless"
            main+=" except when "+cond
        elif typ==7:
            mode="if"
            main+=" provided that "+cond
            if state==0:
                fact=pos
        else:
            mode="none"
        expected=(y if mode=="none" or (mode in ("if","only") and state==0)
                  or (mode=="unless" and state==1) else B if mode=="only" and state==1 else U)
        if typ==9:
            expected=U
        rules=[(cap(main)+".","rule")]
        if typ!=5 and typ!=9 and rng.random()<.40:
            rules.append((cap(other)+".","foil"))
        ask=query(rng,a if typ!=9 else b,act)
        if rng.random()<.28 and mode!="none":
            ask=cap(fact)+". "+ask
        elif fact_id!=2 or rng.random()<.6:
            rules.append((cap(fact)+".","fact"))
        rng.shuffle(rules)
        yield dict(id=f"sim-{split}-{i}",category="conditional_"+mode,
                   passage=" ".join(z[0] for z in rules),question=ask,label=expected,
                   sources=[j for j,(_,k) in enumerate(rules,1) if expected!=U and
                            (k=="rule" or (mode!="none" and k=="fact"))],
                   main=main,force=y,mode=mode,relation=state,aligned=typ!=9,
                   target=next(j for j,(_,k) in enumerate(rules,1) if k=="rule"))

def force_samples(split):
    rng=random.Random(520 if split=="train" else 522)
    for _ in range(400 if split=="train" else 50):
        a=rng.choice(PERSON[split])
        act=rng.choice(OTHER[split])
        obj=gerund(act)
        for y in LABELS:
            yield clause(rng,a,act,y),y
        who=re.sub(r'^(the|a|an|each) ','',a)
        variants=[
          ("no "+who+" shall "+act,B), ("no "+who+" may "+act,B),
          ("in no event shall "+a+" "+act,B),
          ("nothing in this chapter shall authorize "+a+" to "+act,U),
          ("nothing in this section shall require "+a+" to "+act,U),
          ("nothing in this title shall be construed to prohibit "+obj,U),
          ("nothing in an order shall modify the authority of "+a,B),
          ("it shall be unlawful for "+a+" to "+act,B),
          ("it is unlawful to "+act,B), ("it is optional to "+act,P),
          ("it is mandatory to "+act,D), (obj+" is prohibited",B),
          (obj+" is a matter of discretion",P),(obj+" is voluntary",P),
          (obj+" is compulsory",D),(obj+" is optional",P),
          ("the commission requires "+a+" to "+act,D),
          ("the court permits "+a+" to "+act,P),
          ("the court directs "+a+" not to "+act,B),
          ("the law forbids "+a+" to "+act,B), (obj+" is strictly barred",B),
          (obj+" is a choice",P), (obj+" is an option",P), ("it is permissible for "+a+" to "+act,P),
          ("the law allows "+a+" to "+act,P), ("the law bans "+obj,B),
          ("the law requires "+a+" to "+act,D), ("the law permits "+a+" to "+act,P),
          (obj+" is not mandatory",U), ("there is no obligation to "+act,U), ("do not "+act,B),
          ("the order does not require "+a+" to "+act,U),
          (a+" may "+act+" without giving notice",P),
          (a+" shall "+act+" whether or not the officer agrees",D),
          (a+" shall "+act+" not later than the last business day",D),
          (a+" shall "+act+" as may be necessary",D),
          ("notwithstanding any other provision, "+a+" may "+act,P)]
        yield from rng.sample(variants,6)
        # A waiver cancels a particular duty. It does not decide permission.
        if _%4==0:
            yield a+" is exempt from the duty to "+act,U
            yield a+" is exempted from the requirement to "+act,U
            yield a+" shall not be required to "+act,U
            yield a+" may, but need not, "+act,P
            yield a+" shall not "+act,B
            yield a+" must "+act,D

def law_queries(root,split):
    rng=random.Random(555 if split=="train" else 556)
    laws=get_seeds(root)[split]
    for i,row in enumerate(laws):
        rule=row["quote"]
        if len(MARK.split(rule))!=1:
            continue
        choices=[(row['yes'],True),(row['no'],False),
                 (row["who"]+" "+gerund(row["action"]),True),
                 (row["who"]+" "+gerund(row["alt"]),False),
                 (row["other"]+" "+gerund(row["action"]),False)]
        for j,(phrase,yes) in enumerate(choices):
            for rep in range(3):
                other=rng.choice([s for s in laws if s["section"]!=row["section"] and
                                  len(MARK.split(s["quote"]))==1 and s["who"]!=row["who"]])
                order=[row] if not rep else [row,other] if rep==1 else [other,row]
                target=order.index(row)+1
                phrase_q=rng.choice(["How is {} classified?","What is the status of {}?",
                    "What does the provision establish regarding {}?","Under the text, how is {} treated?"]).format(phrase)
                fact=row.get("fact","All conditions are satisfied and no exception applies.").rstrip(".")
                yield dict(id=f"prior-{split}-{i}-{j}-{rep}",category="prior_provision",
                    passage=" ".join(s["quote"] for s in order),question=fact+". "+phrase_q,
                    label=row["label"] if yes else U,sources=[target] if yes else [],
                    sections=[s["section"] for s in order],target=target,aligned=yes)

def build(root):
    from tokenizers import Tokenizer
    from trainlaw05 import cases
    tok=Tokenizer.from_file(str(root/"satya03c/data/tokenizer.json"))
    new=cases(root)
    seen=set()
    train_docs={r["section"]:r["text"] for r in map(json.loads,(root/"satya0-v1/data/train.jsonl").read_text().splitlines())}
    old={r["section"] for split in get_seeds(root).values() for r in split}
    held=sorted({s for r in new for s in r["sections"]})
    assert not old.intersection(held)
    random.Random(2221).shuffle(held)
    dev=set(held[::5])
    dest=root/"satya05"
    dest.mkdir(exist_ok=True)
    counts={}
    for split in ("valid","train"):
        out=[]
        for r in [*new,*law_queries(root,split),*generated(split,6400 if split=="train" else 1024,122+(split=="train"))]:
            if r.get("sections"):
                if r["sections"][0] in held and any((s in dev)!=(split=="valid") for s in r["sections"]):
                    continue
                for s,t in zip(r["sections"],MARK.split(r["passage"]),strict=True):
                    assert t in train_docs[s],s
            key=r["passage"]+" "+r["question"]
            if key in seen or len(tok.encode(key).ids)>242:
                continue
            seen.add(key)
            out.append(r)
        f=dest/f"{split}.jsonl"
        f.write_text("".join(json.dumps(r)+"\n" for r in out))
        counts[split]=dict(count=len(out),classes=Counter(r["label"] for r in out),
            sections=sorted({s for r in out for s in r.get("sections",[])}),file=digest(f))
    assert not set(counts["train"]["sections"]) & set(counts["valid"]["sections"])
    (dest/"corpus.json").write_text(json.dumps(counts,indent=2))
    print([(k,v['count'],len(v['sections']),v['classes']) for k,v in counts.items()])

if __name__=="__main__":
    import sys
    build(Path(sys.argv[1]))
