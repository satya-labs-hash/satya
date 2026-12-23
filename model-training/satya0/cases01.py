"""Counterfactual rules for Satya-0.1. All generated statements are fictional."""
from collections import Counter
from hashlib import sha256
from itertools import chain
import json
from pathlib import Path
import random

LABELS = ("permitted", "prohibited", "required", "unknown")
WORDS = (" permitted", " prohibited", " required", " insufficient")
SUFFIX = "\nThe legal status of the action is"
ROLES = {
    "train": "broker dealer court bank owner employee employer agency officer organization trustee attorney member board producer worker importer licensee creditor debtor claimant provider carrier student manager company registrar commission client operator manufacturer".split(),
    "valid": "custodian administrator resident passenger firm principal author publisher".split(),
    "test": "parent partner sponsor auditor director contractor tenant buyer seller supplier customer researcher editor lender".split(),
}
ACTIONS = {
    "train": [
        "file a claim", "publish a notice", "copy the file", "open the account",
        "release the document", "collect a fee", "disclose the record", "store the report",
        "sign the agreement", "request a copy", "send a notice", "attend the hearing",
        "accept the payment", "change the address", "transfer the funds", "inspect the evidence",
    ],
    "valid": ["issue a decision", "return the request", "review the schedule", "examine the books"],
    "test": ["register the parcel", "return the payment", "retain the notice", "share the data",
             "send the invoice", "deliver a copy"],
}
FACTS = {
    "train": ["the certificate", "the signature", "the receipt", "the approval",
              "the permit", "the waiver", "the payment", "the registration"],
    "valid": ["the stamp", "the entry"],
    "test": ["the authorization", "the seal", "the attachment", "the written consent"],
}
MODALS = (
    ("may", "may not", "must"),
    ("is allowed to", "is not allowed to", "is required to"),
    ("has the right to", "has no right to", "has a duty to"),
    ("can choose to", "must not", "shall"),
    ("is permitted to", "is prohibited from taking this action:", "is obliged to"),
    ("is authorized to", "is forbidden to", "is under a duty to"),
    ("may, but need not,", "shall not", "has an obligation to"),
)
CATEGORIES = ("modality", "exception", "evidence", "unknown", "invariant")


def rule(role, act, form, outcome):
    return f"The {role} {MODALS[form][outcome]} {act}."


def question(role, act, style):
    return (
        f"What is the rule for the {role} to {act}?",
        f"Assess the action of the {role}: {act}.",
        f"The {role} wants to {act}. What applies?",
        f"Determine the status of this action: the {role} would {act}.",
    )[style]


def conditional(role, act, fact, normal, special, exception, style):
    if exception:
        if style == 0:
            return f"{normal} Exception: if {fact} is on file, the following rule applies instead. {special}"
        if style == 1:
            return f"General rule: {normal} When {fact} is on file, this overrides the general rule: {special}"
        return f"{normal} The sole exception applies when {fact} is on file. In that case: {special}"
    if style == 0:
        return f"If {fact} is on file: {special} Otherwise: {normal}"
    if style == 1:
        return f"When {fact} is absent: {normal} When it is on file: {special}"
    return f"The status of {fact} controls the outcome. On file: {special} Absent: {normal}"


def evidence(fact, present, style):
    options = (
        (f"The record confirms {fact} is absent.", f"The record confirms {fact} is on file."),
        (f"Evidence: {fact} is not on file.", f"Evidence: {fact} is on file."),
        (f"The clerk found no copy of {fact}. Its absence is confirmed.",
         f"The clerk confirmed {fact} was filed."),
        (f"It is established that {fact} is missing.", f"It is established that {fact} is present."),
    )
    return options[style][int(present)]


def uncertain(fact, style):
    return (
        f"The record does not say whether {fact} is on file.",
        f"One report says {fact} is on file. Another says it is absent. Neither has priority.",
        f"No evidence about {fact} is available.",
        f"The file contains equally credible, conflicting accounts of the presence of {fact}.",
        f"It remains unresolved whether {fact} has been filed.",
    )[style]


def make_pair(rng, split, category, index):
    role = rng.choice(ROLES[split])
    act = rng.choice(ACTIONS[split])
    fact = rng.choice(FACTS[split])
    transfer = split == "test"
    style = 2 if transfer else rng.randrange(2)
    prompt = question(role, act, 3 if transfer else rng.randrange(3))
    first, second = rng.sample(range(3), 2)
    form = rng.randrange(len(MODALS))
    general = rule(role, act, form, first)
    special = rule(role, act, form, second)
    positive = rng.choice((True, False))
    fact_style = 3 if transfer else rng.randrange(3)
    observed = evidence(fact, positive, fact_style)
    if category == "modality":
        statements = [general, special]
        answers = [first, second]
    elif category == "invariant":
        # Change a detail explicitly unrelated to the legal outcome.
        detail = rng.choice(["cover", "envelope", "folder", "stamp", "label"])
        shades = rng.sample(["red", "white", "green", "blue", "black", "yellow"], 2)
        statements = [f"{general} The {detail} is {colour}." for colour in shades]
        answers = [first, first]
    else:
        exception = category == "exception" or (category == "unknown" and index % 2 == 0)
        policy = conditional(role, act, fact, general, special, exception, style)
        if category == "unknown":
            alternative = uncertain(fact, 4 if transfer else rng.randrange(4))
            alternative_answer = 3
        else:
            alternative = evidence(fact, not positive, fact_style)
            alternative_answer = first if positive else second
        answers = [second if positive else first, alternative_answer]
        statements = [f"{policy} {e}" for e in (observed, alternative)]
    rows = [(s + " " + prompt, LABELS[i]) for s, i in zip(statements, answers)]
    rng.shuffle(rows)
    return {"category": category, "prompt": [r[0] for r in rows], "label": [r[1] for r in rows]}


def generate(previous):
    rng = random.Random(413)
    seen = set()
    data = {}
    for split, per_category in (("train", 1024), ("valid", 96), ("test", 128)):
        examples = []
        for category in CATEGORIES:
            for index in range(per_category):
                for _ in range(1000):
                    row = make_pair(rng, split, category, index)
                    if not seen.intersection(row["prompt"]):
                        break
                else:
                    raise ValueError("Not enough unique examples")
                row["id"] = f"{split}-{category}-{index}"
                seen.update(row["prompt"])
                examples.append(row)
        data[split] = examples

    old = json.loads((previous / "synthetic.json").read_text())
    # Preserve the original two-choice interface with examples drawn from train only.
    held_out = {text for k in old if k != "train" for text, _ in chain.from_iterable(old[k])}
    held_out.update(text for pair in json.loads((previous / "permission-reversal.json").read_text())["pairs"]
                    for text, _ in pair)
    replay = rng.sample(old["train"], 256)
    binary = list(chain.from_iterable(replay))
    counterfactual = set()
    while len(counterfactual) < 512:
        role = rng.choice(ROLES["train"])
        act = rng.choice(ACTIONS["train"])
        form = rng.randrange(len(MODALS))
        counterfactual.add((role, act, form))
    for role, act, form in sorted(counterfactual):
        request = rng.choice([f"The {role} asks to {act}. The request is",
                              f"The {role} wants to {act}. The application is"])
        for outcome in (0, 1):
            binary.append((rule(role, act, form, outcome) + " " + request, 1 - outcome))
    if held_out.intersection(p for p, label in binary) or held_out.intersection(seen):
        raise ValueError("Legacy test material in the new samples")
    return data, binary


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save_data(folder, previous):
    data, binary = generate(previous)
    folder.mkdir(parents=True, exist_ok=False)
    files = {}
    for name, rows in {**data, "binary": binary}.items():
        path = folder / f"{name}.jsonl"
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        files[name] = {"rows": len(rows), "sha256": digest(path)}
        if name != "binary":
            files[name]["labels"] = dict(Counter(v for r in rows for v in r["label"]))
    (folder / "manifest01.json").write_text(json.dumps(files, indent=2) + "\n")
    return files


def read_data(folder, name):
    path = folder / f"{name}.jsonl"
    expected = json.loads((folder / "manifest01.json").read_text())[name]
    if expected["sha256"] != digest(path):
        raise ValueError(f"Data changed in {name}")
    return [json.loads(line) for line in path.read_text().splitlines()]


if __name__ == "__main__":
    import sys
    print(json.dumps(save_data(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
