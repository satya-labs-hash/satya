"""Independent English assessment using fictional permissions and literal subject names."""

from collections import Counter


_CLASSES = ("ordinary", "repeat", "absent")
_ACTIONS = (
    "book a rehearsal slot", "sign the delivery slip", "rent the outdoor screen",
    "use the staff entrance", "move the scoreboards", "print the day passes",
    "hire a second van", "reserve the corner table", "choose a keynote speaker",
    "order a replacement part", "post the route map", "open the storage shed",
    "distribute the minutes", "unlock the recording booth", "cancel a reservation",
    "publish the program",
)


def _subject(family, index):
    """96 unique names per family. Each name occurs in a single pair."""
    i = index % 12
    j = (index // 12 + index) % 8
    if family == 0:
        first = "Arden Zuri Emmett Jae Sonia Tariq Petra Hugo Meena Miles Hazel Luca".split()
        last = "Tilling Axton Walesby Lormond Givens Rothwell Milroy Vennard".split()
        return f"{first[i]} {last[j]}"
    if family == 1:
        prefix = "Wrenfield Bramblewood Hazelford Wintervale Harrowick Mallowbrook Greyston Bellstead Copperleaf Aldercombe Ivoryhill Gladestone".split()
        suffix = "Society Association Cooperative Company Alliance Foundation Guild Institute".split()
        return f"{prefix[i]} {suffix[j]}"
    if family == 2:
        prefix = "Jal Qym Harv Dyn Esk Taz Minv Virr Loz Yul Koss Fenq".split()
        suffix = "ovi arin enix uxel eko orel avi uno".split()
        return prefix[i] + suffix[j]
    venue = "aquarium fairground hotel college conference resort harbor theater stadium studio gallery festival".split()
    role = "coordinator administrator director assistant overseer representative treasurer manager".split()
    return f"the {venue[i]} {role[j]}"


# Each alternative denotes a permission or an explicit prohibition. There
# are no duties and no implicit permissions for parties outside a clause.
_TWO = (
    (
        "The charter says that {a} {x} {act}, while {b} {y} {act}.",
        "Under this charter, can {who} {act}?",
        "may", "may not",
    ),
    (
        "The policy {x} {a} to {act}. It {y} {b} to {act}.",
        "How does the policy treat a decision by {who} to {act}?",
        "permits", "forbids",
    ),
    (
        "For this season, {a} {x} to {act}. For the same period, {b} {y} to {act}.",
        "Is it permissible for {who} to {act} this season?",
        "is authorized", "is not permitted",
    ),
    (
        "By order of the chair, {a} {x} {act}. In the same order, {b} {y} {act}.",
        "What is the ruling on whether {who} may {act}?",
        "is free to", "must not",
    ),
)


_EXTRA = (
    "The register lists {left} and {right} on page six.",
    "An attendance log records that {left} and {right} attended the briefing.",
    "Both {left} and {right} received a copy of the calendar.",
    "A separate directory gives contact details for {left} and {right}.",
)


# Both questions repeat a neutral descriptor from the source. Only the named
# party has a known status. The missing party is never named in the premises.
_ONE = (
    (
        "A note in the blue folder says that {a} {x} {act}. "
        "For anyone not named, the note leaves permission undecided.",
        "According to the note in the blue folder, can {who} {act}?",
        "may", "must not",
    ),
    (
        "The policy on the east wall {x} {a} to {act}. "
        "It gives no basis for deciding the rights of any unlisted party.",
        "What does the policy on the east wall establish about whether {who} can {act}?",
        "allows", "forbids",
    ),
    (
        "The circular with a green border states that {a} {x} to {act}. "
        "Permission for anyone else is unknown.",
        "Using the circular with a green border, determine whether {who} may {act}.",
        "is permitted", "is expressly forbidden",
    ),
    (
        "Under the memo dated Friday, {a} {x} {act}. "
        "No conclusion can be drawn about parties the memo does not mention.",
        "According to the memo dated Friday, what is the status of a plan by {who} to {act}?",
        "has permission to", "may not",
    ),
)


def _build():
    for category_index, category in enumerate(_CLASSES):
        for form in range(4):
            for family in range(4):
                for block in range(4):
                    offset = 2 * (16 * category_index + 4 * form + block)
                    a, b = (_subject(family, offset + k) for k in (0, 1))
                    if (block + block // 2 + family + form) % 2:
                        a, b = b, a
                    act = _ACTIONS[(form * 4 + family + 5 * block + category_index) % 16]
                    template = _ONE if category == "absent" else _TWO
                    rule, ask, permit, prohibit = template[form]
                    x, y = (permit, prohibit) if block < 2 else (prohibit, permit)
                    body = rule.format(a=a, b=b, act=act, x=x, y=y)
                    if category == "repeat":
                        left, right = (a, b) if (block + form) % 2 else (b, a)
                        extra = _EXTRA[form].format(left=left, right=right)
                        body = f"{extra} {body}" if (family + form) % 2 else f"{body} {extra}"
                    subjects = (a, b) if block % 2 == 0 else (b, a)
                    status = {
                        a: "permitted" if block < 2 else "prohibited",
                        b: "prohibited" if block < 2 else "permitted",
                    }
                    if category == "absent":
                        status[b] = "unknown"
                    row = {
                        "id": f"seal02-{category}-{form}-{family}-{block}",
                        "category": category,
                        "prompt": [body + " " + ask.format(who=s, act=act) for s in subjects],
                        "label": [status[s] for s in subjects],
                    }
                    yield row, (a, b), body, form, family


def cases():
    return [row for row, *_ in _build()]


def _check():
    rows = cases()
    assert len({r["id"] for r in rows}) == len(rows) == 192
    texts = [p for row in rows for p in row["prompt"]]
    assert len(set(texts)) == 384 and max(len(t.split()) for t in texts) <= 64
    seen = set()
    by_cell = Counter()
    for row, (a, b), body, form, family in _build():
        category = row["category"]
        assert a != b and not seen.intersection((a, b))
        seen.update((a, b))
        counts = {"ordinary": (1, 1), "repeat": (2, 2), "absent": (1, 0)}
        assert (body.count(a), body.count(b)) == counts[category]
        p, q = (t[len(body):] for t in row["prompt"])
        left, right = (a, b) if a in p else (b, a)
        assert p.count(left) == q.count(right) == 1 and p.replace(left, right) == q
        first, second = row["label"]
        assert first != second
        if category == "absent":
            assert (first == "unknown") == (left == b)
            assert (second == "unknown") == (right == b)
        else:
            assert {first, second} == {"permitted", "prohibited"}
        by_cell[category, form, family, left == a, row["label"][int(left == b)]] += 1
    assert len(by_cell) == 192 and set(by_cell.values()) == {1}
    for category in _CLASSES:
        group = [r for r in rows if r["category"] == category]
        assert len(group) == 64
        for position in (0, 1):
            expected = {"permitted": 32, "prohibited": 32}
            if category == "absent":
                expected = {"permitted": 16, "prohibited": 16, "unknown": 32}
            assert Counter(r["label"][position] for r in group) == expected


if __name__ == "__main__":
    _check()
