"""Second, separately recorded training mix. No evaluation sets are imported."""
from pathlib import Path
import json
import random

from cases01 import LABELS, digest, read_data, ROLES, ACTIONS, FACTS


def clause(rng, who, act, label):
    variants = (
        ["may", "can", "is free to", "is entitled to", "is allowed to", "may choose to",
         "has permission to", "may, at its discretion,", "is permitted to", "is authorized to"],
        ["may not", "must not", "cannot", "is not allowed to", "is barred from the following action:",
         "is forbidden to", "is not permitted to", "shall not", "has no permission to", "must never"],
        ["must", "is obligated to", "is required to", "shall", "has to", "is bound to",
         "is obliged to", "has a duty to", "has an obligation to", "must always"],
    )
    return f"The {who} {rng.choice(variants[label])} {act}."


def observation(rng, subject, state):
    present = ["present", "available", "valid", "confirmed", "approved", "on record",
               "on file", "included in the file", "in the register"]
    absent = ["absent", "not present", "missing", "not on file", "unavailable",
              "not included", "not on record", "not in the register"]
    if state == 2:
        return rng.choice([
            f"We cannot determine whether {subject} is present.",
            f"There is no information on the status of {subject}.",
            f"It is not known whether {subject} is on record.",
            f"The record is silent on {subject}.",
            f"Nothing establishes the presence or absence of {subject}.",
            f"The evidence on {subject} is incomplete.",
            f"Two equally reliable statements disagree about {subject}. The conflict cannot be resolved.",
            f"It is unclear if {subject} was included.",
            f"The records conflict about {subject}, and neither controls.",
        ])
    lead = rng.choice(["", "It is confirmed that ", "An inspection shows ", "The record says ",
                       "The clerk finds ", "Evidence confirms ", "In this case ", "The file shows "])
    sentence = f"{lead}{subject} is {rng.choice(present if state else absent)}."
    return sentence[0].upper() + sentence[1:]


def make(rng, split, index):
    role = rng.choice(ROLES[split])
    act = rng.choice(ACTIONS[split])
    fact = rng.choice(FACTS[split])
    first, second = rng.sample(range(3), 2)
    general = clause(rng, role, act, first)
    special = clause(rng, role, act, second)
    query = rng.choice([
        f"How does the rule treat the decision to {act}?",
        f"What applies to the {role}?",
        f"How should the action be classified?",
        f"The {role} plans to {act}. What is the status of this action?",
        "What follows under the rule?",
        f"Can the {role} {act}?",
        "Which rule applies here?",
        f"What is the status of the action by the {role}?",
    ])
    kind = index % 5
    negative = rng.choice(["absent", "missing", "not present", "not on file"])
    positive = rng.choice(["present", "on file", "available", "on record"])
    if kind == 0:
        name = "modality"
        distractor = rng.choice(["", "The form has a cover page. ", "The file bears a date. "])
        statements = [distractor + general, distractor + special]
        labels = [first, second]
    else:
        # Normal is absence and special is presence, independent of which is stated first.
        name = ("", "evidence", "exception", "unknown", "unknown")[kind]
        rule = rng.choice([
            f"If {fact} is {positive}, {special[0].lower()+special[1:]} Otherwise, {general[0].lower()+general[1:]}",
            f"If {fact} is {negative}: {general} In all other cases: {special}",
            f"With {fact}: {special} Without it: {general}",
            f"When {fact} is {negative}: {general} If it is {positive}: {special}",
            f"Where {fact} is {positive}: {special} Where it is {negative}: {general}",
        ])
        if kind in (2, 4):
            rule = rng.choice([
                f"{general} However, if {fact} is {positive}, the rule changes. {special}",
                f"{general} There is an exception for cases with {fact}. In those cases: {special}",
                f"Normally: {general} If {fact} is {positive}, apply this exception instead: {special}",
                f"{special} Except when {fact} is {negative}. Then: {general}",
                f"{special} The exception applies only if {fact} is {negative}. In that event: {general}",
                f"{general} A different rule applies if {fact} is {positive}: {special}",
            ])
        states = [0, 1] if kind < 3 else [rng.randrange(2), 2]
        labels = [(first, second, 3)[state] for state in states]
        fact_first = rng.random() < 0.2
        observations = [observation(rng, fact, state) for state in states]
        statements = [f"{e} {rule}" if fact_first else f"{rule} {e}" for e in observations]
    items = [(f"{statement} {query}", LABELS[label])
             for statement, label in zip(statements, labels, strict=True)]
    rng.shuffle(items)
    return {"id": f"variation-{split}-{index}", "category": name,
            "prompt": [p for p, _ in items], "label": [v for _, v in items]}


def prepare(source, folder):
    rng = random.Random(902)
    data = folder / "data"
    data.mkdir(parents=True, exist_ok=False)
    files = {}
    seen = set()
    for split, retained, extra in [("train", 1536, 4096), ("valid", 160, 320)]:
        previous = read_data(source / "data", split)
        rows = rng.sample(previous, retained)
        seen.update(p for row in previous for p in row["prompt"])
        for i in range(extra):
            for _ in range(100):
                row = make(rng, split, i)
                if not seen.intersection(row["prompt"]):
                    break
            else:
                raise ValueError("Could not produce unique input")
            seen.update(row["prompt"])
            rows.append(row)
        path = data / f"{split}.jsonl"
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        files[split] = {"rows": len(rows), "sha256": digest(path)}
    # Preserve the same binary tasks, and replay the old generated test only at evaluation.
    for name in ("binary", "test"):
        path = data / f"{name}.jsonl"
        path.write_bytes((source / "data" / path.name).read_bytes())
        files[name] = {"rows": len(path.read_text().splitlines()), "sha256": digest(path)}
    (data / "manifest01.json").write_text(json.dumps(files, indent=2) + "\n")


if __name__ == "__main__":
    import sys
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
