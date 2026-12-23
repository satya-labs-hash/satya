"""Extra training for the readout. Deliberately difficult one-word near matches."""
import sys
from pathlib import Path
import random
from cases01 import read_data,digest,LABELS
from corpus03 import gerund
from train import log_json
from check01 import read
import scope03
import mlx.core as mx


def pairs():
    rng=random.Random(4203)
    names="Wexford Polos Farlan Norden Invar Creste Dalby Arden Alder Pallin Zelco Venton Roth Osric Faenza Jesko Yarrow Kenzo Vollen Jakko Nelva Birch Mora Arla Eliot".split()
    acts="verify retain discard store index seal retrieve inspect present review duplicate".split()
    files="bonds permits deposits receipts affidavits agreements licenses diagrams instruments records".split()
    roles="Bureau Society Group Partnership Company Council District".split()
    modals=[["may","is authorized to","is allowed to"],["may not","must not","shall not"],["shall","must","is required to"]]
    questions=["How is {} treated?","What does the rule say about {}?",
               "What is the status of {} under this section?", "How do we classify {}?",
               "How does this statute treat {}?","What does the paragraph establish about {}?"]
    for i in range(1200):
        a,b=rng.sample(names,2)
        if i%6!=4:
            tail=rng.choice(roles)
            a,b=a+" "+tail,b+" "+tail
        if rng.random()<.4:
            x,y=rng.sample("primary regional chief assistant interim designated acting temporary".split(),2)
            title=rng.choice("inspector coordinator assessor representative superintendent".split())
            a,b="the "+x+" "+title,"the "+y+" "+title
        v,w=rng.sample(acts,2)
        m,n=rng.sample(files,2)
        y,z=rng.sample([0,1,2],2)
        noun=rng.choice(["the original ","the archived ","the amended ","the "])
        action=v+" "+noun+m
        other=(v+" "+noun+n) if i%2 else (w+" "+noun+m)
        def clause(who,k):
            return rng.choice([who+" "+rng.choice(modals[k])+" "+action,
                       who+" "+("has the right","has no authority","has a duty")[k]+" to "+action,
                       "the directive "+("permits","forbids","requires")[k]+" "+who+" to "+action,
                       "for "+who+", "+gerund(action)+" is "+("permissible","prohibited","mandatory")[k]])
        lhs=clause(a,y)
        msg=rng.choice([b+" is listed on the form","The minutes mention "+b,
                        "An acknowledgement was delivered to "+b,b+" observed the proceedings"])
        if i%4==0:
            norm=lhs+"."
        elif i%4==1:
            norm=rng.choice([msg+". "+lhs+".",lhs+". "+msg+".",
                             lhs+" with a copy to "+b+".","Upon a filing from "+b+", "+lhs+"."])
        elif i%4==2:
            norm=lhs+" following instructions from "+b+"."
        else:
            clauses=[lhs,clause(b,z)]
            rng.shuffle(clauses)
            norm=". ".join(clauses)+"."
        norm=rng.choice(["","The applicable order states that ","The regulation provides that "])+norm
        prompt=rng.choice(questions)
        invert=rng.randrange(3)
        def ask(x,verb):
            if invert==1:
                return norm+" "+prompt.format(gerund(verb)+" by "+x)
            if invert==2:
                return norm+" For "+x+", "+prompt.format(gerund(verb)).lower()
            return norm+" "+prompt.format(x+" "+gerund(verb))
        yield ask(a,action),y
        if i%4 in (1,3) or i%3==0:
            yield ask(b,action),z if i%4==3 else 3
        else:
            yield ask(a,other),3


def run(root):
    mx.set_cache_limit(128*1024*1024)
    folder=root/"satya03c"
    data=list(pairs())
    assert len(set(q for q,y in data))==len(data)
    net,t=scope03.load(folder)
    raw=scope03.predict(net,scope03.vectors([q for q,y in data],t),t)
    log_json(folder/"near.json",dict(model=digest(folder/"model.safetensors"),code=digest(Path(__file__)),
             examples=[dict(prompt=q,label=y,raw=v.tolist()) for (q,y),v in zip(data,raw,strict=True)]))


if __name__=="__main__":
    run(Path(sys.argv[1]))
