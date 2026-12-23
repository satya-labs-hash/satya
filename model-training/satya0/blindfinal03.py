"""Independent follow-up exam. All tasks use invented English provisions only.

Each pair keeps its entire provision unchanged. Optional conduct, an
express ban, a positive duty and a gap in the text are distinct answers.
A bystander's appearance in the text gives no authority to perform an act.
"""
from collections import Counter


_LABEL = ("permitted", "prohibited", "required")
_KIND = ("absent", "incidental", "action", "control")

# Two possible actors and a neutral third party.
_WHO = (
    ("Orla Finch", "Ishan Carr", "Alba Dyer"),
    ("Mika Lutz", "Salma Neri", "Vera Holt"),
    ("the ticket agent", "the platform agent", "the timekeeper"),
    ("the site supervisor", "the equipment supervisor", "the visiting auditor"),
    ("Old Creek Union", "Mill Park Union", "Noble Point Trust"),
    ("Rowan Textiles", "Conifer Textiles", "Taymore Press"),
    ("Iverra", "Dolven", "Nezra"),
    ("Zorvia", "Palken", "Firona"),
    ("Kemi Rowe", "Bastian Rowe", "Jae Hsu"),
    ("the deputy custodian", "the chief custodian", "the event secretary"),
    ("the northern team", "the southern team", "the central office"),
    ("Harbor Finch Group", "Harbor Wren Group", "Tulip Road Partners"),
)

_ACT = (
    ("calibrate the wind gauge", "pack the wind gauge"),
    ("repair the display case", "insure the display case"),
    ("redraw the seating plan", "publish the seating plan"),
    ("polish the trophy", "engrave the trophy"),
    ("stamp the luggage tags", "stamp the meal vouchers"),
    ("lock the engine shed", "lock the linen room"),
    ("rent the upstairs office", "rent the delivery cart"),
    ("order the winter uniforms", "order the spare bulbs"),
    ("replace the toll sign", "book the conference suite"),
    ("survey the west lawn", "weigh the copper coils"),
    ("clean the marble steps", "arrange the afternoon recital"),
    ("label the seed jars", "purchase the clock tower"),
)

# Each frame places a second or third person somewhere in the record.
# Both questions in a pair use the same query form.
_FRAMES = (
    (
        "The resolution {verb} {who} to {act}.",
        ("empowers", "expressly forbids", "requires"),
        "The list of those present includes {bystander}.",
        "What follows from the resolution for {who} wishing to {act}?",
    ),
    (
        "It is {verb} for {who} to {act}.",
        ("permissible", "impermissible", "compulsory"),
        "The printed statement was handed to {bystander}.",
        "What, if anything, is settled here about whether {who} can or must {act}?",
    ),
    (
        "The revised order provides that {who} {verb} {act}.",
        ("may at will", "shall not", "shall"),
        "The clerk delivered a duplicate of the order to {bystander}.",
        "What force does this order have for {who} in deciding whether to {act}?",
    ),
    (
        "In the new schedule, {who} {verb} to {act}.",
        ("has the option", "is expressly forbidden", "is obliged"),
        "The schedule bears a note of receipt from {bystander}.",
        "What provision, if any, governs a choice by {who} to {act}?",
    ),
    (
        "The commission ruled that {who} {verb} {act}.",
        ("is at liberty to", "must never", "is under a duty to"),
        "The minutes name {bystander} as an observer.",
        "Does the text give {who} a choice, a ban, a duty or no answer about whether to {act}?",
    ),
    (
        "The operating manual {verb} {who} to {act}.",
        ("authorizes", "expressly forbids", "obliges"),
        "A bound edition of the manual went to {bystander}.",
        "What does the manual establish for {who} regarding a proposal to {act}?",
    ),
    (
        "On this site, {who} {verb} to {act}.",
        ("has express permission", "is not allowed", "has a binding obligation"),
        "A copy of the site conditions was mailed to {bystander}.",
        "If {who} plans to {act}, how is the planned conduct classified here?",
    ),
    (
        "The panel declares that {who} {verb} {act}.",
        ("is entitled but not obliged to", "may under no circumstances", "must"),
        "The panel's secretary read the declaration to {bystander}.",
        "How does the declaration affect whether {who} may or must {act}?",
    ),
)


def cases():
    rows = []
    for k, kind in enumerate(_KIND):
        for f, (norm, verbs, aside, query) in enumerate(_FRAMES):
            for i in range(6):
                j = i + 6 * (f % 2)
                one, two, third = _WHO[j]
                if (f // 2 + i + k) % 2:
                    one, two = two, one
                a, b = _ACT[(j + 3*k) % len(_ACT)]
                if (f // 2 + j) % 2:
                    a, b = b, a
                status = (i + f // 2 + k) % 3
                first = norm.format(who=one, verb=verbs[status], act=a)
                note = aside.format(bystander=two if kind == "incidental" else third)
                clauses = [first]
                q = [query.format(who=one, act=a), query.format(
                    who=one if kind == "action" else two,
                    act=b if kind == "action" else a)]
                labels = [_LABEL[status], "unknown"]
                if kind == "control":
                    alternative = (status + 1 + i // 3) % 3
                    clauses.append(norm.format(who=two, verb=verbs[alternative], act=a))
                    labels[1] = _LABEL[alternative]
                    if (i + f) % 2:
                        clauses.reverse()
                    clauses.insert((i + f) % 3, note)
                    flip = f >= 4
                else:
                    clauses.insert((i + f // 2 + f + k) % 2, note)
                    flip = (i // 3 + k + int(f >= 4)) % 2
                if flip:
                    q.reverse()
                    labels.reverse()
                provision = " ".join(clauses)
                rows.append(dict(id=f"sealed-{kind}-{f+1}-{i+1}", category=kind,
                                 prompt=[provision+" "+question for question in q],
                                 label=labels))
    return rows


def _check():
    rows = cases()
    assert len({r["id"] for r in rows}) == len(rows) == 192
    assert len({p for r in rows for p in r["prompt"]}) == 384
    persons = [s for triple in _WHO for s in triple]
    actions = [s for pair in _ACT for s in pair]
    counts = Counter()
    for row in rows:
        parts = [p.rsplit(". ", 1) for p in row["prompt"]]
        assert parts[0][0] == parts[1][0]
        for (rule, question), answer in zip(parts, row["label"], strict=True):
            missing = answer == "unknown"
            who, = [s for s in persons if s in question]
            action, = [s for s in actions if s in question]
            assert question.endswith("?")
            assert (who not in rule) == (missing and row["category"] == "absent")
            assert (action not in rule) == (missing and row["category"] == "action")
            assert sum(n in rule for n in persons) >= 2
            counts[row["category"], who, missing] += 1
            counts[row["category"], action, missing] += 1
    for k in _KIND:
        group = [r for r in rows if r["category"] == k]
        assert len(group) == 48
        for offset in range(0, len(group), 6):
            block = group[offset:offset+6]
            if k == "control":
                expected = [(a, b) for a in _LABEL for b in _LABEL if a != b]
            else:
                expected = [pair for a in _LABEL for pair in ((a, "unknown"),("unknown", a))]
            assert Counter(tuple(r["label"]) for r in block) == Counter(expected)
    for a, b, _ in _WHO:
        for name in (a, b):
            for k in ("absent", "incidental"):
                assert counts[k, name, True] == counts[k, name, False] == 2
    for action in actions:
        assert counts["action", action, True] == counts["action", action, False] == 2
    print(Counter(r["category"] for r in rows),
          Counter(y for r in rows for y in r["label"]))


if __name__ == "__main__":
    _check()
