"""Train/validation only. Paired negative controls for retrieval among unrelated statutes."""
import sys,json,random,re
from pathlib import Path
from corpus03c import get_seeds
from corpus03 import gerund
from extract04 import load,extract
from binding04 import content
from route04 import terms
from cases01 import digest

def generate(root,split):
    rng=random.Random(447 if split=="train" else 448)
    laws=[s for s in get_seeds(root)[split] if not re.search(r'[.?!]\s',s["quote"])]
    rng.shuffle(laws)
    for i,s in enumerate(laws):
        own=set(content(terms(s["quote"])))
        question_vocab=set(content(terms(s["yes"]+" "+s["no"]+" "+s["alt"]+" "+s["other"])))
        partners=[r for r in laws if r["section"]!=s["section"] and s["who"]!=r["who"]
                  and not set(content(terms(r["quote"]))) & question_vocab]
        for j,d in enumerate(rng.sample(partners,min(4,len(partners)))):
            pair=[s,d]
            rng.shuffle(pair)
            a=pair.index(s)
            passage=" ".join(r["quote"] for r in pair)
            fact=s.get("fact","All stated requirements are met and no exception applies").rstrip(".").replace(". ",", and ")
            prefixes=[fact+", so how is {} treated?",fact+", so what follows for {}?",
                      fact+", so what does the text say about {}?",fact+", so how does the provision classify {}?"]
            template=rng.choice(prefixes)
            for phrase,k in [(s["yes"],True),(s["no"],False),
                             (s["who"]+" "+gerund(s["action"]),True),
                             ((s["other"]+" "+gerund(s["action"])) if j%2 else s["who"]+" "+gerund(s["alt"]),False)]:
                label=s["label"] if k else "unknown"
                local=["unknown"]*2
                local[a]=label
                yield dict(id=f"{split}-{i}-{j}",category="law_coverage",passage=passage,
                           question=template.format(phrase),label=label,sources=[a+1] if k else [],
                           local=local,sections=[r["section"] for r in pair])

def run(root):
    net,tok=load(root)
    seen=set()
    dest=root/"satya04"
    for split in ("train","valid"):
        seen.update((s["passage"],s["question"]) for s in
                    map(json.loads,(dest/"data"/(split+".jsonl")).read_text().splitlines()))
        rows=[]
        for r in generate(root,split):
            key=(r["passage"],r["question"])
            if key in seen or len(tok.encode(" ".join(key)).ids)>235:
                continue
            rows.append(r)
            seen.add(key)
        extract(net,tok,rows)
        rows=[r for r in rows if r["route"]=="binding" and len(r["clauses"])==2
              and [c["sentence"] for c in r["clauses"]]==[1,2]]
        path=dest/("gap-"+split+".jsonl")
        path.write_text("".join(json.dumps(r)+"\n" for r in rows))
        print(split,len(rows),sum(r["label"]=="unknown" for r in rows),digest(path))


if __name__=="__main__":
    run(Path(sys.argv[1]))
