"""Broader source and wording coverage. No decisions or score files are read."""
from pathlib import Path
from collections import Counter,defaultdict
import sys
import json
import random
import re
from cases01 import ACTIONS,LABELS,digest,read_data
from corpus03 import legal_rows,cap,pair,gerund,PERSON,OTHER
from corpus02 import actors

INTRO=["", "The following provision applies. ", "Use only the excerpt below. ",
       "Assume the stated preconditions hold. ", "Read the quoted law on its own. ",
       "This is the applicable provision. Do not assume powers not specified here. ",
       "Assume the quoted text governs the matter and that no other exception applies. ",
       "Treat all requirements stated in this passage as satisfied. ",
       "Decide only on the basis of the supplied sentence. ",
       "The issue is limited to this paragraph. "]
CONTEXT=["", "The filing was timely. ", "All the stated prerequisites are met. ",
         "All conditions are satisfied. No special exception applies. ",
         "There is no dispute concerning the filing date. ",
         "The relevant procedure was followed. ", "No further order has been made. "]
QUESTION=["How does the law classify {a} {g}?",
          "What does the sentence say about {a} {g}?",
          "Under these circumstances, how is {a} {g} treated?",
          "Which status does the text assign to {a} {g}?",
          "What does the quoted language establish about {a} {g}?",
          "How does this provision characterize {a}'s decision to {v}?",
          "Is there a rule for {a} to {v} in this matter?",
          "How does the provision treat the act of {a} {g}?",
          "Can {a} {v} under this section?",
          "Is {a} entitled to {v} on these facts?",
          "How is a decision by {a} to {v} classified under this sentence?",
          "How does this provision address a request by {a} to {v}?",
          "What follows for {a} if the proposal is to {v}?",
          "What status does the paragraph assign to the proposed action by {a} to {v}?",
          "Classify {a} {g} using only this section."]
PHRASES=[
    ("may","may not","shall"),
    ("may","shall not","shall"),
    ("is authorized to","must not","is required to"),
    ("has discretion to","is forbidden to","has a duty to"),
    ("is permitted to","is not allowed to","must"),
    ("may","may not","must"),
    ("is empowered to","is not permitted to","has an obligation to"),
]


def q(style,a,v):
    return style.format(a=a,v=v,g=gerund(v))


def qframe(rng,quote,fact):
    return (rng.choice(INTRO)+rng.choice(['"'+quote+'"','"'+quote+'"',quote])+
            " "+fact.strip()+" ").replace("  "," ")


def gold_pair(rng,src,split,i):
    v=src["action"]
    a=src["who"]
    b=src["other"]
    w=src["alt"]
    fact=src.get("fact") or rng.choice(CONTEXT[2:4]+[""])
    f=rng.choice([fact,fact,"",rng.choice(CONTEXT[2:4])])
    style=rng.choice(QUESTION)
    paraphrase=src.get("paraphrase",v)
    act=rng.choice([v,paraphrase])
    stem=qframe(rng,src["quote"],f)
    label=src["label"]
    mode=rng.randrange(10)
    pos=stem+q(style,a,act)
    second="unknown"
    if mode<3:
        neg=stem+q(style,b,act)
        kind="actor"
    elif mode<6:
        neg=stem+q(style,a,w)
        kind="action"
    elif mode==6:
        neg=pos.replace(src["quote"],rng.choice(["[material unavailable]","[omitted]",
                    "A restaurant may display a menu by the door.","The county shall mark the hiking trail."]))
        kind="removed"
    else:
        # Two renderings of supported questions to counter the "always abstain" shortcut.
        alt=rng.choice([s for s in QUESTION if s!=style])
        neg=qframe(rng,src["quote"],fact)+q(alt,a,paraphrase)
        second=label
        kind="reword"
    return pair(rng,f"long-{split}-{i}",kind,[pos,neg],[label,second],
                section=src["section"],quote=src["quote"])


def new_law(rng,split,i):
    a,b,c=actors(rng,split) if rng.random()<.5 else rng.sample(PERSON[split],3)
    v,w=rng.sample(OTHER[split]+ACTIONS[split],2)
    label=rng.randrange(3)
    role=rng.choice(PHRASES)[label]
    n=rng.randrange(2,95)
    lead=rng.choice(["","Except as provided in subsection (b) of this section, ",
        f"Within {n} days after a request has been filed with {c}, ",
        "Subject to any limitations contained in this chapter, ",
        f"Whenever a notice has been served on {b}, ","If the record is complete, ",
        "Notwithstanding any other provision of this title, "])
    tail=rng.choice(["",f" upon receipt of a written request from {c}",
        f" on behalf of {b} in accordance with subsection (a)",
        f" after providing notice to {b} in the prescribed form",
        f" after consultation with {b} concerning the subject matter of the proceeding",
        " in the manner specified by the regulations issued under this section"])
    sentence=f"{a} {role} {v}"
    if label==1 and rng.random()<.55:
        interest=re.sub(r"^(a |an |the |each )","",a)
        sentence=rng.choice([f"no {interest} shall {v}",f"it shall be unlawful for {a} to {v}",
                             f"in no event may {a} {v}"])
    elif rng.random()<.2:
        sentence=f"the statute {('authorizes','forbids','requires')[label]} {a} to {v}"
    quote=cap(lead+sentence+tail)+"."
    fact=rng.choice(["","The request was served in time. All prerequisites are met.",
                     f"The matter is before {c}. None of the exceptions applies.",
                     f"The application by {b} is complete. All conditions are met.",
                     "The prescribed procedure was followed, and no exception applies."])
    s=qframe(rng,quote,fact)
    field=rng.choice(QUESTION)
    pos=q(field,a,v)
    mode=i%5
    if mode in (0,1):
        other=q(field,b,v)
    elif mode in (2,3):
        other=q(field,a,w)
    else:
        other=q(rng.choice([x for x in QUESTION if x!=field]),a,v)
    return pair(rng,f"complex-{split}-{i}","long_form",[s+pos,s+other],
                [LABELS[label],LABELS[label] if mode==4 else "unknown"])


def generate(root,dest):
    import longtrain03
    seeds=legal_rows(root,random.Random(3205))
    data_path=root/"satya0-v1/data/train.jsonl"
    extra=longtrain03.cases(data_path)
    # Reproduce the archived 03b text prior to the last wording correction.
    # 03c takes the reviewed source directly and never replays these questions.
    for r in extra:
        r["fact"]=r["fact"].replace("the interval under subparagraph (C)","the interval required by subparagraph (C)")
    rng=random.Random(8303)
    old_sections={r["section"] for subset in seeds.values() for r in subset}
    grouped=defaultdict(list)
    for row in extra:
        if row["section"] not in old_sections:
            grouped[row["section"]].append(row)
    for label in LABELS[:3]:
        group=[k for k in grouped if grouped[k][0]["label"]==label]
        rng.shuffle(group)
        split_at=max(1,len(group)//5)
        for i,k in enumerate(group):
            seeds["valid" if i<split_at else "train"].extend(grouped[k])
    seen=set()
    manifests={}
    for split,real,syn,replay,more in [("train",2048,1536,1024,512),("valid",256,160,96,64)]:
        samples=seeds[split]
        prepared=read_data(root/"satya03/data",split)
        ordinary=[r for r in prepared if "section" not in r]
        rows=rng.sample(ordinary,replay)
        used={p for r in rows for p in r["prompt"]}
        early=[r for r in read_data(root/"satya02-data",split) if not used.intersection(r["prompt"])]
        rows.extend(rng.sample(early,more))
        seen.update(p for row in prepared+rows for p in row["prompt"])
        for kind,count in (("gold",real),("synth",syn)):
            for i in range(count):
                if kind=="gold" and i%len(samples)==0:
                    rng.shuffle(samples)
                for trial in range(400):
                    r=(gold_pair(rng,samples[i%len(samples)],split,i) if kind=="gold"
                       else new_law(rng,split,i))
                    if len(set(r["prompt"]))==2 and not seen.intersection(r["prompt"]):
                        break
                else:
                    raise ValueError("Duplicate data")
                seen.update(r["prompt"])
                rows.append(r)
        path=dest/f"{split}.jsonl"
        path.write_text("".join(json.dumps(r)+"\n" for r in rows))
        manifests[split]=dict(sha256=digest(path),rows=len(rows),seeds=len(samples),
            sections=len({s["section"] for s in samples}),labels=Counter(y for r in rows for y in r["label"]))
    binary=dest/"binary.jsonl"
    binary.write_bytes((root/"satya03/data/binary.jsonl").read_bytes())
    manifests["binary"]=dict(sha256=digest(binary),rows=1024)
    (dest/"manifest01.json").write_text(json.dumps(manifests,indent=2)+"\n")
    print(manifests)


if __name__=="__main__":
    root=Path(sys.argv[1])
    dest=root/"satya03b/data"
    dest.mkdir(parents=True,exist_ok=False)
    generate(root,dest)
