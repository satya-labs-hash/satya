"""Independent English scope exam. All provisions, roles and settings are fictional.

Each question concerns only the stated provision. An explicit duty takes
the required label. Permission is optional. An unregulated person or act
is unknown. Naming a recipient, observer or copyist assigns no such duty.
"""
from collections import Counter


_LABELS = ("permitted", "prohibited", "required")
_KINDS = ("absent", "incidental", "action", "control")

_PARTIES = (
    ("Juno Hayek", "Ravi Stone"),
    ("Ada Morel", "Tobin Duan"),
    ("the park steward", "the gallery warden"),
    ("the night porter", "the stage manager"),
    ("Pinehaven Guild", "Amberfield Guild"),
    ("Westby Circle", "Redleaf Circle"),
    ("Ceyrin", "Lunavo"),
    ("Trevik", "Yolani"),
    ("Mira Sol", "Stefan Sol"),
    ("the east coordinator", "the west coordinator"),
    ("the junior curator", "the senior curator"),
    ("Aster Wharf Society", "Briar Hall Society"),
)

# Each pair changes only the object, only the verb, or both. No act
# requires or precludes its alternative by definition.
_ACTS = (
    ("unlock the ticket booth", "unlock the supply cabinet"),
    ("inspect the garden gate", "inspect the rehearsal room"),
    ("reserve the minibus", "reserve the banquet hall"),
    ("weigh the wool bales", "weigh the seed bags"),
    ("photograph the mosaic", "restore the mosaic"),
    ("paint the wooden sign", "move the wooden sign"),
    ("translate the journal", "bind the journal"),
    ("polish the brass plaque", "measure the brass plaque"),
    ("tune the piano", "print the route map"),
    ("rent the projector", "water the hedge"),
    ("replace the stage lamp", "count the folding chairs"),
    ("raise the festival banner", "pack the pottery"),
)
_ING = dict(zip(
    "unlock inspect reserve weigh photograph restore paint move translate bind polish "
    "measure tune print rent water replace count raise pack".split(),
    "unlocking inspecting reserving weighing photographing restoring painting moving "
    "translating binding polishing measuring tuning printing renting watering replacing "
    "counting raising packing".split(),
    strict=True,
))

# Rule wording, terms in label order, neutral mention, final question.
_FORMS = (
    (
        "The hall code states that {who} {term} {act}.",
        ("may", "must not", "must"),
        "A courtesy copy of the code was sent to {who}.",
        "What does this code say about {who} {doing}?",
    ),
    (
        "Under the posted terms, {who} {term} {act}.",
        ("is free to", "is forbidden to", "is required to"),
        "The witness register lists {who}.",
        "How do these terms treat a plan by {who} to {act}?",
    ),
    (
        "The handbook {term} {who} to {act}.",
        ("allows", "forbids", "requires"),
        "The page was transcribed by {who}.",
        "For {who}, what does the handbook establish about {doing}?",
    ),
    (
        "The charter says {who} {term} {act}.",
        ("may choose to", "may not", "has an obligation to"),
        "The list of observers includes {who}.",
        "Under this charter, what status applies if {who} intends to {act}?",
    ),
    (
        "According to the venue rules, {who} {term} {act}.",
        ("is authorized to", "is not permitted to", "has a duty to"),
        "The venue rules were read aloud to {who}.",
        "How do the rules classify the decision of {who} to {act}?",
    ),
    (
        "For {who}, {doing} {term} under this directive.",
        ("is optional", "is prohibited", "is compulsory"),
        "The archive copy bears a date stamp supplied by {who}.",
        "What does the directive specify about {doing} by {who}?",
    ),
)


def _words(who, act):
    verb, rest = act.split(" ", 1)
    return dict(who=who, act=act, doing=f"{_ING[verb]} {rest}")


def _pair(kind_index, form_index, scene):
    kind = _KINDS[kind_index]
    rule, terms, mention, question = _FORMS[form_index]
    block = scene // 3
    subject, other = _PARTIES[scene]
    if (block // 2 + form_index + kind_index) % 2:
        subject, other = other, subject
    activity = (scene + 2 * form_index + 3 * kind_index) % len(_ACTS)
    act, alternative = _ACTS[activity]
    if (form_index + activity // 6) % 2:
        act, alternative = alternative, act
    status = (scene + form_index + kind_index) % 3
    first = _words(subject, act)
    second = _words(subject, alternative) if kind == "action" else _words(other, act)
    clauses = [rule.format(term=terms[status], **first)]
    answers = [_LABELS[status], "unknown"]
    if kind == "incidental":
        clauses.append(mention.format(who=other))
        if (block // 2 + form_index // 2) % 2:
            clauses.reverse()
    if kind == "control":
        opposite = (status + 1 + (block // 2 + form_index) % 2) % 3
        clauses.append(rule.format(term=terms[opposite], **second))
        answers[1] = _LABELS[opposite]
    provision = " ".join(clauses)
    questions = [provision + " " + question.format(**args) for args in (first, second)]
    if (block + kind_index + int(form_index in (1, 2, 5))) % 2:
        questions.reverse()
        answers.reverse()
    return dict(id=f"scope-{kind}-{form_index+1}-{scene+1:02d}",
                category=kind, prompt=questions, label=answers)


def cases():
    return [_pair(k, f, i) for k in range(len(_KINDS))
            for f in range(len(_FORMS)) for i in range(len(_PARTIES))]


def _check():
    rows = cases()
    assert len({r["id"] for r in rows}) == len(rows) == 288
    assert len({p for r in rows for p in r["prompt"]}) == 576
    for row in rows:
        a, b = row["prompt"]
        assert a.rsplit(". ", 1)[0] == b.rsplit(". ", 1)[0]
        assert a.endswith("?") and b.endswith("?")
        assert row["label"][0] != row["label"][1]
        assert row["label"].count("unknown") == int(row["category"] != "control")
    for kind in _KINDS:
        selected = [r for r in rows if r["category"] == kind]
        assert len(selected) == 72
        for f in range(6):
            block = selected[12*f:12*f+12]
            outcomes = Counter(tuple(r["label"]) for r in block)
            expected = {(a, b): 2 for a in _LABELS for b in _LABELS if a != b}
            if kind != "control":
                expected = {pair: 2 for a in _LABELS
                            for pair in ((a, "unknown"), ("unknown", a))}
            assert outcomes == expected, (kind, f, outcomes)
    print(len(rows), Counter(r["category"] for r in rows),
          Counter(answer for row in rows for answer in row["label"]))


if __name__ == "__main__":
    _check()
