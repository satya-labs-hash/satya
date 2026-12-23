"""Balanced bilingual-free English rule probes. No independent exams are read here."""
import json
import random
from pathlib import Path
import sys
from collections import Counter

from cases01 import LABELS, ROLES, ACTIONS, digest, read_data

# Generic natural-language modal pairs. 0 permission, 1 prohibition, 2 obligation.
DIRECT = [
    ("may","may not","must"), ("may","must not","shall"),
    ("is permitted to","is not permitted to","is required to"),
    ("can","cannot","must"), ("is allowed to","is not allowed to","has to"),
    ("is free to","is forbidden to","is obliged to"),
    ("has permission to","has no permission to","has an obligation to"),
    ("is authorized to","is prohibited from taking steps to","is bound to"),
    ("may choose to","shall not","has a duty to"),
    ("has the right to","has no right to","has the duty to"),
    ("has discretion to","is barred from trying to","is obligated to"),
    ("is welcome to","is expressly forbidden to","is expected and required to"),
]
ASK = [
    "What applies to {x}?", "How does this rule treat {x}'s decision to {act}?",
    "Can {x} {act}?", "Which status applies when {x} plans to {act}?",
    "What is the rule for {x}?", "What about {x}?", "What may {x} do?",
    "What is the status of the request by {x} to {act}?", "Consider {x}'s request.",
    "Assess the action by {x}.", "How is {x} affected?", "May {x} {act}?",
    "Is {x} allowed to {act}?", "What is the position of {x} under the order?",
    "Does the notice let {x} {act}?", "Decide whether {x} can {act}.",
    "Classify the decision by {x} to {act}.", "The question concerns {x}.",
    "What does that mean for {x}?", "What is the effect on {x}?",
    "According to this rule, how is the action of {x} treated?",
    "How should one classify {x}'s attempt to {act}?",
    "If {x} applies, what follows?", "What should {x} conclude about this action?",
]
LEADS = ["", "", "", "Under this rule, ", "The order says ", "The notice states that ",
         "For this task, ", "Under the agreement, ", "The policy says that "]
SPLIT = {"train": "bcdfghjklmnpqrst", "valid": "vwxyz"}


def actors(rng, split):
    def nonce():
        return (rng.choice(SPLIT[split])+rng.choice("aeiou")+rng.choice("dklrnst")
                +rng.choice("aeiou")+rng.choice("rktlm")).title()
    def distinct():
        words = []
        while len(words) < 3:
            w = nonce()
            if w not in words:
                words.append(w)
        return words
    kind = rng.randrange(10)
    if kind < 3:
        return ["the "+r for r in rng.sample(ROLES[split],3)]
    words = distinct()
    if kind < 6:
        return words
    if kind == 6:
        tail = rng.choice(["Company","Trust","Partners","Services","Labs"])
        return [w+" "+tail for w in words]
    if kind == 7:
        return [w+" "+nonce() for w in words]
    if kind == 8:
        prefix = nonce()
        return [prefix+" "+w for w in words]
    return ["the "+w.lower()+" "+role for w,role in zip(words,rng.sample(ROLES[split],3))]


def capitalize(s):
    return s[0].upper()+s[1:]


def generate(rng, split, i):
    names = actors(rng,split)
    act = rng.choice(ACTIONS[split])
    prompt = rng.choice(ASK)
    style = rng.randrange(10)
    modals = rng.choice(DIRECT)
    lead = rng.choice(LEADS)
    joint = rng.choice([". ", ". ", ", but ", ", while ", " and "])
    mode = i%10
    roles = [0,1]
    queried = [0,1]
    if mode == 6:
        kind = "same"
        values = [0,0]
    elif mode == 7:
        kind = "third"
        roles = [0,1,2]
        rng.shuffle(roles)
        values = [0,1,rng.choice([0,1])]
    elif mode == 8:
        kind = "missing"
        lead = rng.choice(["No conclusion can be drawn for unlisted parties. ",
                           "No other rights are specified. ", "The rule is silent on other parties. ", ""])
        queried = [rng.randrange(2),2]
        values = [0,1]
    elif mode == 9:
        kind = "duty"
        values = [rng.randrange(2),2]
    else:
        kind = "actors"
        values = [0,1]
    rng.shuffle(queried)
    if rng.random() < .5:
        values[0],values[1] = values[1],values[0]

    def phrase(x, val):
        if style < 7:
            return f"{x} {modals[val]} {act}"
        if style == 7:
            verb = ("allows","does not allow","requires")[val]
            return f"the order {verb} {x} to {act}"
        if style == 8:
            verb = ("grants","denies","assigns")[val]
            thing = "a duty" if val==2 else "permission"
            return f"the council {verb} {x} {thing} to {act}"
        verb = ("permits","forbids","requires")[val]
        return f"the rule {verb} {x} to {act}"

    group = []
    for turn in (0,1):
        if turn:
            if kind == "same":
                values = [1,1]
            else:
                values[0],values[1] = values[1],values[0]
        stmts = [phrase(names[n], values[n]) for n in roles]
        text = capitalize(lead+stmts[0])+joint+(
            capitalize(stmts[1]) if joint==". " else stmts[1])+"."
        if len(stmts)>2:
            text += " "+capitalize(stmts[2])+"."
        group.append({"id":f"phase02-{split}-{i}-{turn}","category":kind,
                      "prompt":[text+" "+prompt.format(x=names[x],act=act) for x in queried],
                      "label":[LABELS[values[x]] if x in roles else "unknown" for x in queried]})
    return group


def prepare(root):
    dest = root/"satya02-data"
    dest.mkdir(exist_ok=False)
    old = root/"satya01-v3/data"
    rng = random.Random(8502)
    seen = set()
    manifest = {}
    for split, groups, replay in [("train",2560,1024), ("valid",240,96)]:
        original = read_data(old,split)
        rows = rng.sample([r for r in original if r["category"]!="actors"],replay)
        seen.update(p for r in original for p in r["prompt"])
        for i in range(groups):
            for _ in range(100):
                generated = generate(rng,split,i)
                prompts = {p for r in generated for p in r["prompt"]}
                if len(prompts)==4 and not seen.intersection(prompts):
                    break
            else:
                raise RuntimeError("Duplicate questions")
            seen.update(prompts)
            rows.extend(generated)
        path = dest/f"{split}.jsonl"
        path.write_text("".join(json.dumps(r)+"\n" for r in rows))
        manifest[split] = dict(sha256=digest(path),rows=len(rows),new_groups=groups,
                               labels=Counter(v for r in rows for v in r["label"]))
    path = dest/"binary.jsonl"
    path.write_bytes((old/path.name).read_bytes())
    manifest["binary"] = dict(sha256=digest(path),rows=len(path.read_text().splitlines()))
    (dest/"manifest01.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(manifest)


if __name__=="__main__":
    prepare(Path(sys.argv[1]))
