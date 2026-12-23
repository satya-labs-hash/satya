"""New scope questions. Only the legal training split is available to this generator."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import random
import sys

from cases01 import digest,LABELS,ACTIONS,read_data
from corpus02 import actors

OTHER = {
    "train": ["retain the invoice","publish the manual","withdraw the motion","disclose the address",
              "sell the property","charge a penalty","certify the copy","update the register",
              "file the notice","print the statement","obtain a receipt","release the payment",
              "read the report","process a refund","sign the report","approve the claim",
              "send the certificate","pay the balance","amend the lease","record the order"],
    "valid":["challenge the result","forward the application","request a decision","reject the offer"],
}
PERSON = {"train":["the secretary","the clerk","a license holder","the court","an officer","each agent",
                   "the administrator","the association","the trustee","a producer","the purchaser",
                   "the insurer","the governor","a foreign corporation","the board of directors",
                   "the head of the agency","the district judge","the chief executive","the director",
                   "the applicant","the borrower","a member of the council","the commission"],
          "valid":["the town supervisor","the finance office","the inspector","the customer","the deputy",
                   "the local tribunal","a legal representative","the applicant's adviser"]}
MODAL = [
 ("may","shall not","shall"),("may","may not","shall"),("may","must not","must"),
 ("is permitted to","is not permitted to","is required to"),
 ("is authorized to","is forbidden to","has a duty to"),
 ("can","cannot","is obliged to"),("has the right to","has no right to","is bound to"),
 ("is allowed to","is not allowed to","must"),("has permission to","has no permission to","shall"),
 ("is free to","may not","has an obligation to"),
]
PREFACES=[
 "", "", "", "Assume all conditions in the excerpt are satisfied. ",
 "For this question use only the quoted text. Do not infer any other powers. ",
 "Read the following provision. Assume all exceptions are inapplicable. ",
 "Apply only this paragraph. Facts required by it are stipulated. ",
 "Consider the provision on its own. Silence does not imply a ban or authorization. ",
 "The parties have complied with all prerequisites. No exception is at issue. ",
 "Assume this provision applies to the matter and all stated conditions hold. ",
 "Read the supplied rule on its own terms. ",
]
LEADS = ["", "", "For purposes of this section, ", "Following the hearing, ",
         "Subject to the provisions of this chapter, ", "Upon receipt of a written request, ",
         "Under paragraph (2), in the absence of any contrary order, ",
         "Notwithstanding the provisions of the preceding subsection, "]
ACT_Q = ["What does the text say about {a} taking steps to {v}?",
         "How is the action by {a} to {v} treated?",
         "How does the passage classify {a} {g}?",
         "What is the status of {a}'s decision to {v} under this rule?",
         "Can {a} {v}?", "Under the provision, may {a} {v}?",
         "Does the section allow {a} to {v}?",
         "What does this rule provide regarding {a} {g}?",
         "How should the proposed action of {a} to {v} be classified?",
         "Classify {a} {g} under the quoted language.",
         "How is {a} {g} characterized by the provision?",
         "How does the statute treat the request by {a} to {v}?",
         "What is the legal status of {a} {g} in these circumstances?",
         "According to the record, is {a} authorized to {v}?",
         "What is the position of {a} with respect to the decision to {v}?",
         "How is the act of {a} {g} described?", "Assess whether {a} can {v}."]
WHO_Q = ["Which status applies to {a}?","How is {a} treated?","What applies to {a}?",
         "What does the document say about {a}?","According to the rule, what can {a} do?",
         "Under this policy, what is the position of {a}?"]


def gerund(v):
    first,_,rest=v.partition(" ")
    inflected={"be":"being","lie":"lying","get":"getting","refer":"referring",
               "submit":"submitting","begin":"beginning","permit":"permitting",
               "set":"setting","win":"winning","stop":"stopping","pay":"paying"}
    word=inflected.get(first,(first[:-1] if first.endswith("e") and not first.endswith("ee") else first)+"ing")
    return (word+" "+rest).strip()


def question(style,a,v):
    return style.format(a=a,v=v,g=gerund(v))


def cap(s):
    return s[0].upper()+s[1:]


def frame(rng,quote):
    lead=rng.choice(PREFACES)
    marked=rng.choice(['"'+quote+'"',quote,quote])
    return lead+marked+" "


def pair(rng,idx,kind,questions,labels,**meta):
    if rng.random()<.5:
        questions=questions[::-1]
        labels=labels[::-1]
    return dict(id=idx,category=kind,prompt=questions,label=labels,**meta)


def synthetic(rng,split,i):
    n=i%10
    names=rng.sample(PERSON[split],3) if rng.random()<.4 else actors(rng,split)
    a,b,c=names
    actions=OTHER[split]+ACTIONS[split]
    v,w=rng.sample(actions,2)
    first,other=rng.sample(range(3),2)
    fmt=rng.choice(MODAL)
    shape=rng.randrange(10)
    def clause(who,act,label):
        if shape==1:
            verb=("permits","forbids","requires")[label]
            return f"the order {verb} {who} to {act}"
        if shape==2:
            adj=("permissible","prohibited","mandatory")[label]
            return f"it is {adj} for {who} to {act}"
        if shape==3 and label==1:
            return f"under no circumstances may {who} {act}"
        return f"{who} {fmt[label]} {act}"
    first_clause=clause(a,v,first)
    subject=b
    test_act=v
    other_label="unknown"
    clauses=[first_clause]
    info=[]
    if n in (0,1):
        kind="absent"
        if n==1:
            clauses.append(clause(c,v,other))
    elif n in (2,3,4):
        kind="incidental"
        if n==2:
            info=[rng.choice([f"{b} attended the last meeting",f"{b} recorded the discussion",
                              f"a courtesy copy was sent to {b}",f"{b} is listed as a contact"])]
        elif n==3:
            first_clause=rng.choice([f"after consultation with {b}, ",f"on written application by {b}, ",
                                    f"upon receiving a notice from {b}, "])+first_clause
            clauses=[first_clause]
        else:
            clauses=[first_clause+rng.choice([f" on behalf of {b}",f" after notifying {b}",
                      f" following consultation with {b}",f" for the benefit of {b}"])]
    elif n in (5,6,7):
        kind="different_action"
        subject=a
        test_act=w
        if n==6:
            clauses.append(clause(b,w,other))
        if n==7:
            info=[f"{b} asked about a proposal to {w}"]
    else:
        kind="both"
        other_label=LABELS[other]
        if n==9:
            subject=a
            test_act=w
        clauses.append(clause(subject,test_act,other))
    rng.shuffle(clauses)
    clauses[0]=rng.choice(LEADS)+clauses[0]
    if rng.random()<.18:
        info.append(rng.choice(["This section was revised in July","The hearing was public",
                                "The policy was filed yesterday","The document contains two pages"]))
    for note in info:
        clauses.insert(rng.randrange(len(clauses)+1),note)
    quote=" ".join(cap(cl)+"." for cl in clauses)
    source=frame(rng,quote) if rng.random()<.62 else quote+" "
    style=rng.choice(WHO_Q if test_act==v and rng.random()<.28 else ACT_Q)
    return pair(rng,f"new-{split}-{i}",kind,
                [source+question(style,a,v),source+question(style,subject,test_act)],
                [LABELS[first],other_label])


def legal_rows(root,rng):
    import lawtrain03
    path=root/"satya0-v1/data/train.jsonl"
    items=lawtrain03.cases(path)
    pool=defaultdict(list)
    sections={r["section"]:r["text"] for r in map(json.loads,path.read_text().splitlines())}
    for case in items:
        if case["quote"] not in sections[case["section"]] or case["label"] not in LABELS[:3]:
            raise ValueError("Unverified source")
        pool[case["section"]].append(case)
    groups=list(pool)
    rng.shuffle(groups)
    # Group by section to avoid putting rewordings in validation.
    held=set()
    for key in LABELS[:3]:
        candidates=[s for s in groups if any(r["label"]==key for r in pool[s])]
        if len(candidates)<3:
            raise ValueError("Too few independent sections")
        held.update(candidates[:max(1,len(candidates)//5)])
    return {split:[r for s in groups if (s in held)==(split=="valid") for r in pool[s]]
            for split in ("train","valid")}


def statute(rng,case,split,i):
    a=case["who"]
    v=case["action"]
    style=rng.choice(ACT_Q)
    pos=question(style,a,v)
    quote=case["quote"]
    source=frame(rng,quote)
    mode=i%5
    if mode==0:
        kind="removed"
        wrong=source.replace(quote,rng.choice(["[withheld]","[no text]","[omitted]",""]))+pos
    else:
        kind="scope" if mode<=2 else "activity"
        alt=(case["other"],v) if mode<=2 else (a,case["alt"])
        wrong=source+question(style,*alt)
    return pair(rng,f"law-{split}-{i}","law_"+kind,[source+pos,wrong],
                [case["label"],"unknown"],section=case["section"],quote=quote)


def generate(root,dest):
    rng=random.Random(3205)
    seeds=legal_rows(root,rng)
    files={}
    seen=set()
    for split,synthetic_size,real_size,keep in [("train",3072,1024,1024),("valid",320,128,128)]:
        # Interleave shuffled seeds rather than associating a source with one type of negative.
        old=read_data(root/"satya02-repeat/data",split)
        rows=rng.sample(old,keep)
        seen.update(p for row in rows for p in row["prompt"])
        for kind,size in [("scope",synthetic_size),("law",real_size)]:
            for i in range(size):
                if kind=="law" and i%len(seeds[split])==0:
                    rng.shuffle(seeds[split])
                for _ in range(200):
                    row=(synthetic(rng,split,i) if kind=="scope" else
                         statute(rng,seeds[split][i%len(seeds[split])],split,i))
                    if len(set(row["prompt"]))==2 and not seen.intersection(row["prompt"]):
                        break
                else:
                    raise ValueError("Not enough distinct questions")
                seen.update(row["prompt"])
                rows.append(row)
        file=dest/f"{split}.jsonl"
        file.write_text("".join(json.dumps(row)+"\n" for row in rows))
        files[split]=dict(rows=len(rows),sha256=digest(file),sections=len({a["section"] for a in seeds[split]}),
                          seeds=len(seeds[split]),labels=Counter(y for r in rows for y in r["label"]),
                          types=Counter(r["category"] for r in rows))
    path=dest/"binary.jsonl"
    pairs=read_data(root/"satya02-repeat/data","binary")
    path.write_text("".join(json.dumps(a)+"\n" for a in rng.sample(pairs,1024)))
    files["binary"]=dict(rows=1024,sha256=digest(path))
    (dest/"manifest01.json").write_text(json.dumps(files,indent=2)+"\n")
    print(json.dumps(files,indent=2))


if __name__=="__main__":
    root=Path(sys.argv[1])
    dest=root/"satya03/data"
    dest.mkdir(parents=True,exist_ok=False)
    generate(root,dest)
