"""Independent training rehearsal of previously learned capabilities. No stored exams."""
from pathlib import Path
import random,sys,json
from cases01 import ACTIONS,LABELS,digest
from corpus02 import actors,ASK,DIRECT,LEADS
from corpus03 import cap
from corpus04 import FORMS,parts
from route04 import analyze

def produce():
    rng=random.Random(1261)
    seen=set()
    for i in range(2300):
        a,b,c=actors(rng,"train")
        name=rng.choice("record contract office agency clerk director order statement filing agreement policy".split())
        action=rng.choice(ACTIONS["train"])
        other=rng.choice([act for act in ACTIONS["train"] if act!=action])
        y,z=rng.sample(range(3),2)
        form=rng.choice(DIRECT)
        lead=rng.choice(LEADS)
        style=rng.randrange(12)
        def state(actor,value):
            f=parts(actor,action)
            if style<3:
                s=f"{actor} {form[value]} {action}"
            elif style==3:
                s="it is "+["allowed","forbidden","mandatory"][value]+" for "+actor+" to "+action
            elif style==4:
                s=f"the {name} "+["authorizes","does not authorize","requires"][value]+f" {actor} to {action}"
            elif style==5:
                s=f"the {name} "+["allows","does not allow","requires"][value]+f" {actor} to {action}"
            elif style==6:
                s="the council "+["grants","denies","assigns"][value]+" "+actor+" "+("a duty" if value==2 else "permission")+" to "+action
            elif style==7:
                s=["grants","denies","assigns"][value]+" "+actor+" "+("a duty" if value==2 else "permission")+" to "+action
            elif style==8:
                s="they "+["allow","forbid","require"][value]+" "+actor+" to "+action
            elif style==9:
                s="to "+action+", "+actor+" is "+["allowed","forbidden","required"][value]
            elif style==10:
                s=actor+" "+["is entitled but not obliged to","is not permitted to","is expected and obliged to"][value]+" "+action
            else:
                s=rng.choice(FORMS)[value].format(**f)
            return cap(lead+s)+"."
        x,l=state(a,y),state(b,z)
        rules=[(a,x,y),(b,l,z)]
        if i%3==0:
            rules.append((c,state(c,rng.randrange(3)),None))
        else:
            rules.append((None,cap(f"the {name} mentions {a} and {b}."),None))
        rng.shuffle(rules)
        passage=" ".join(r[1] for r in rules)
        query=rng.choice(ASK+["What does this "+name+" determine for {x}?",
                              "Does {x} have a choice, a ban or an obligation to {act} under the terms stated above?",
                              "Is it permissible for {x} to {act} during this period?",
                              "Under the "+name+", what is the status of {x}?",
                              "The {s} asks about {x}. What applies?",
                              "How is {x}'s request treated?","What applies to {x} in this matter?"])
        for u in [a,b] if i%3==0 else [a,rng.choice([c,b])]:
            q=cap(query.format(x=u,s=name,act=action))
            if ". " in q:
                q=f"{cap(u)} requests permission. What applies?"
            if (passage,q) in seen:
                continue
            seen.add((passage,q))
            local=[LABELS[k] if who==u else "unknown" for who,_,k in rules]
            n=[j+1 for j,(who,_,_) in enumerate(rules) if who==u]
            yield dict(id="replay-"+str(i),category="rehearsal",passage=passage,question=q,
                       label=local[n[0]-1] if n else "unknown",sources=n,local=local)

def prepare(root):
    from extract04 import extract,load
    from check01 import read
    net,tok=load(root)
    data=list(produce())
    extract(net,tok,data)
    dest=root/"satya04"
    f=dest/"rehearsal.jsonl"
    for r in data:
        assert all(c["sentence"]<=len(r["local"]) for c in r["clauses"])
    f.write_text("".join(json.dumps(r)+"\n" for r in data))
    print("rehearsal",len(data),digest(f),flush=True)


if __name__=="__main__":
    prepare(Path(sys.argv[1]))
