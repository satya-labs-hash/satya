"""Data-only exam construction and counterfactual tokenization controls."""
from pathlib import Path

from cases01 import digest, LABELS, SUFFIX, ROLES, read_data
from check01 import read, check

EXAMS = {"holdout02.py":"3663566a83f07cfb22708b678c3b4cbe7ac040ef8d406443f59330721fcf3092",
         "controls02.py":"6007d02f3709077f461de19e35f3eaa4864b39bad99e10343d017e843f17f451"}


def revised(ids, t, split):
    """Separate either the actor or one preceding token, with identical decoded text."""
    if not split:
        return ids
    role_ids = {t.encode(" "+r).ids[0] for r in ROLES["train"] if len(t.encode(" "+r).ids)==1}
    vocab = t.get_vocab_size()
    here = [i-(split=="adjacent") for i,v in enumerate(ids) if v%vocab in role_ids]
    check(len(here)==3 and min(here)>=0, "Unexpected role count")
    new = []
    for i,v in enumerate(ids):
        if i not in here:
            new.append(v)
            continue
        key = t.id_to_token(v%vocab)
        if split=="adjacent":
            check(key in ("ĠThe","Ġthe","he"),"Expected a determiner")
        for cut in reversed(range(1,len(key))):
            sub = [t.token_to_id(k) for k in (key[:cut],key[cut:])]
            if None not in sub and t.decode(sub)==t.decode([v%vocab]):
                new.extend(a+(v//vocab)*vocab for a in sub)
                break
        else:
            raise ValueError("Cannot split token")
    check(len(new)==len(ids)+3 and t.decode([v%vocab for v in new])==
          t.decode([v%vocab for v in ids]), "Text or length changed incorrectly")
    return new


def wrap(items, single=False):
    out = []
    size = 1 if single else 2
    for i in range(0,len(items),size):
        row = items[i]
        out.append({"id": row["id"], "category":row.get("category","changes"),
                    "prompt":[a["question"] for a in items[i:i+size]],
                    "label":[a["label"] for a in items[i:i+size]]})
    return out


def diagnostics(root):
    path = root/"satya02-diagnosis"
    groups = {k:wrap(read(path/(k+".json"))) for k in
              ["original","familiar","high","low","multi","first","second","swapped"]}
    for k in ("adjacent","split"):
        groups[k] = groups["original"]
    return groups


def data(root):
    for file, expected in EXAMS.items():
        check(digest(Path(__file__).with_name(file))==expected,"Independent test changed")
    import holdout02, controls02
    old = root/"satya01-v3"
    controls = controls02.cases()
    result = {"unseen":holdout02.cases(), **{k:[r for r in controls if r["category"]==k]
              for k in ("same","missing","third")}}
    seen = set()
    for ds in [root/"satya02-data",*(root/f"satya01-v{i}/data" for i in (1,2,3))]:
        for split in ("train","valid"):
            seen.update(p for r in read_data(ds,split) for p in r["prompt"])
        seen.update(p for p,a in read_data(ds,"binary"))
    for name,rows in result.items():
        prompts = {p for r in rows for p in r["prompt"]}
        check(len(prompts)==2*len(rows) and not prompts.intersection(seen),"Exam contamination")
        seen.update(prompts)
    fresh = result["unseen"]
    check(len(fresh)==256 and all(a["label"]==b["label"][::-1] and
          set(a["label"])==set(LABELS[:2]) for a,b in zip(fresh[::2],fresh[1::2])),
          "Unexpected fresh group sequence")
    result["prior64"] = wrap(read(old/"v3-actors.json"))
    result["renamed"] = wrap(read(old/"swap-roles.json"))
    result["original160"] = wrap(read(old/"v3-actors_train.json"))
    result["wording"] = wrap(read(old/"v3-fresh.json"))
    result["statutes"] = wrap(read(old/"current-statutes.json"),single=True)
    result["independent"] = wrap(read(old/"current-independent.json"))
    result["earlier"] = wrap(read(old/"current-generated.json"))
    return result


def novel_structure():
    """Unseen matched distractors. Same obligation-free status, only a shared irrelevant word changes."""
    names = ["Forel","Kizan","Talix","Cavren","Novak","Brisan","Zirek","Ovenn","Reffo","Urin"]
    out = []
    for i in range(40):
        a,b,c = (names[(i+j)%len(names)] for j in (0,1,2))
        act = ["mark the receipt","move the object","inspect the map","order a copy"][i//10]
        for known in (False,True):
            who = a if known else c
            text = f"The register states {a} may {act}. {b} may not {act}. Information about others is absent."
            p = f"What status applies to {who}?"
            q = f"Under the register, what status applies to {who}?"
            label = "permitted" if known else "unknown"
            out.append(dict(id=f"change-{i}-{known}",category="known" if known else "unknown",
                            prompt=[text+" "+p,text+" "+q],label=[label,label]))
    return out


def consistency():
    """An identical rule with several names, or with an additional neutral mention."""
    import random
    rng = random.Random(804)
    results = {k:[] for k in ("known_names","new_names","shared_name","extra_text","repeated_names")}
    for i in range(64):
        old = ["the "+x for x in rng.sample(ROLES["train"],2)]
        new = ["".join(rng.choices("abcdeghijklmnopqrsu",k=9)).title() for _ in range(2)]
        assert new[0]!=new[1]
        action = ("inspect the logs","sign the record","amend a request","issue the receipt")[i%4]
        form = [("may","may not"),("is allowed to","is forbidden to"),
                ("can","cannot"),("is permitted to","must not")][(i//4)%4]
        first = (i//16)%2
        for mode,rows in results.items():
            a,b = old if mode=="known_names" else new
            if mode=="shared_name":
                a,b = a+" Group",b+" Group"
            lead = ""
            if mode=="repeated_names":
                lead = f"The file covers {a} and {b}. "
            if mode=="extra_text":
                lead = "The file covers July and August. "
            for turn in (0,1):
                k = (turn+first)%2
                rule = (lead + f"Under this rule, {a} {form[k]} {action}, "
                        + f"while {b} {form[1-k]} {action}.")
                rows.append({"id":f"rename-{i}-{turn}", "category":"rename",
                             "prompt":[rule+f" What applies to {n}?" for n in (a,b)],
                             "label":[LABELS[k],LABELS[1-k]]})
    return results
