"""Balance the actor named in the question independently of each assignment of rights."""
import json
from pathlib import Path
import random
import sys

from cases01 import ACTIONS, ROLES, digest, read_data


def build(rng, split, index):
    a, b = rng.sample(ROLES[split], 2)
    act = rng.choice(ACTIONS[split])
    allow, ban = rng.choice([
        ("may", "may not"), ("may", "may not"), ("may", "must not"),
        ("can", "cannot"), ("is permitted to", "is forbidden to"),
        ("is allowed to", "is not allowed to"), ("is entitled to", "is barred from acting to"),
    ])
    ask = rng.choice(["What applies to the {x}?", "Assess the action by the {x}.",
                      "The {x} requests permission. What applies?",
                      "What if the {x} applies?", "Can the {x} {act}?",
                      "The {x} wants to {act}. What applies?",
                      "How is the {x}'s request treated?"])
    style = rng.randrange(6)
    rows = []
    for i, chosen in enumerate([a, b]):
        statements = []
        for person in (a, b):
            modal = allow if person == chosen else ban
            statements.append(f"The {person} {modal} {act}.")
        if style == 4:
            rule = f"The {a} {allow if chosen == a else ban} {act}, but the {b} {allow if chosen == b else ban} {act}."
        elif style == 5:
            rule = f"To {act}, the {a} is {'allowed' if chosen == a else 'forbidden'} and the {b} is {'allowed' if chosen == b else 'forbidden'}."
        else:
            rule = " ".join(statements)
        rows.append({"id": f"actor-{split}-{index}-{i}", "category": "actors",
                     "prompt": [rule + " " + ask.format(x=x, act=act) for x in (a,b)],
                     "label": ["permitted" if x == chosen else "prohibited" for x in (a,b)]})
    return rows


def prepare(src, target):
    rng = random.Random(317)
    dest = target / "data"
    dest.mkdir(parents=True, exist_ok=False)
    manifest = {}
    seen = set()
    for split, retain, groups in (("train", 2048, 2048), ("valid", 160, 160)):
        rows = rng.sample(read_data(src / "data", split), retain)
        seen.update(p for row in rows for p in row["prompt"])
        for index in range(groups):
            for _ in range(100):
                pair = build(rng, split, index)
                prompts = {p for r in pair for p in r["prompt"]}
                if len(prompts) == 4 and not prompts.intersection(seen):
                    break
            else:
                raise ValueError("Duplicate actor question")
            seen.update(prompts)
            rows.extend(pair)
        path = dest / f"{split}.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        manifest[split] = {"rows": len(rows), "sha256": digest(path), "actor_groups": groups}
    for split in ("binary", "test"):
        path = dest / f"{split}.jsonl"
        path.write_bytes((src / "data" / path.name).read_bytes())
        manifest[split] = {"rows": len(path.read_text().splitlines()), "sha256": digest(path)}
    (dest / "manifest01.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
