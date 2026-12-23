"""Independent fictional English scope exam, with sentence-level answer keys.

No rule inherits priority from its location. A direct conflict therefore
remains unresolved. Duplicate authority retains every matching citation.
"""
from collections import Counter
from itertools import groupby
from random import Random


_LABELS = ("permitted", "prohibited", "required")
_KINDS = ("cross_gap", "swap", "same_action", "same_actor",
          "conflict_repeat", "irrelevant", "similar_names", "order")

_PARTIES = (
    ("Lina Merritt", "Lina Harrow", "Darius Venn", "Esme Tan"),
    ("Nola Reeve", "Jasper Reeve", "Callum Iwai", "Greta Dole"),
    ("Clover Lake Union", "Clover Lake Works", "Firhill Guild", "Mallow Team"),
    ("Cedar Bell Trust", "Copper Bell Trust", "Meadow Heath", "Pinewell Society"),
    ("Sennor", "Sennel", "Taruni", "Yevik"),
    ("Peter Arlen", "Nadia Arlen", "Kasia Meyer", "Theo Brown"),
    ("Lark Bay East", "Lark Bay West", "Ember Point", "Valley Crest"),
    ("Malora", "Velora", "Rovin", "Tynek"),
    ("Rowan Vale", "Rowan Pike", "Cleo Finch", "Anton Wong"),
    ("Blue Dune Partners", "Red Dune Partners", "Cape Coast Group", "Falcon Works"),
    ("Nico Arden", "Nico Truong", "Inez Palmer", "Kenji Hale"),
    ("Sera Kwon", "Min Kwon", "Elin Ackroyd", "Abel Maas"),
    ("Maple Row Hall", "Maple Row Farm", "Quartz Dock", "Windmill Park"),
    ("East Landing Office", "West Landing Office", "Hayfield Estate", "Beechwood Center"),
    ("Darin Bell", "Darin Boone", "Zosia Lam", "Kellan Hunt"),
)

_ACTIONS = (
    ("lock the tool room", "lock the ticket kiosk", "paint the railings", "mark the path"),
    ("inspect the roof", "inspect the cellar", "wash the windows", "count the chairs"),
    ("rent the blue cart", "rent the green cart", "replace the canopy", "repair the awning"),
    ("publish the map", "print the map", "seal the exhibits", "move the cabinets"),
    ("copy the minutes", "translate the minutes", "bind the journals", "index the letters"),
    ("measure the field", "drain the field", "trim the hedge", "plant the orchard"),
    ("clean the sculpture", "photograph the sculpture", "catalog the medals", "loan the lantern"),
    ("load the barrels", "label the barrels", "weigh the flour", "order the bottles"),
    ("ring the bell", "polish the bell", "tune the organ", "repair the bench"),
    ("reserve the terrace", "reserve the courtyard", "print the menus", "light the torches"),
    ("audit the register", "scan the register", "file the receipts", "distribute the posters"),
    ("test the engine", "test the brake", "paint the cab", "measure the platform"),
    ("buy the rugs", "buy the curtains", "refinish the floor", "install the mirrors"),
    ("open the south gate", "open the west gate", "charge the radios", "inspect the docks"),
    ("collect the tickets", "collect the badges", "sell the programs", "announce the winners"),
)

_FORMS = (
    ("{who} {m} {act}", ("may", "may not", "must")),
    ("{who} {m} {act}", ("is allowed to", "is forbidden to", "is required to")),
    ("The ordinance {m} {who} to {act}", ("permits", "forbids", "requires")),
    ("Under the local code, {who} {m} {act}", ("is free to", "must not", "shall")),
    ("It is {m} for {who} to {act}", ("permissible", "prohibited", "mandatory")),
    ("The council {m} {who} to {act}", ("authorizes", "expressly forbids", "obliges")),
    ("{who} {m} {act}", ("has permission to", "is not permitted to", "has a duty to")),
    ("For {who}, {doing} is {m}", ("optional", "prohibited", "compulsory")),
    ("{doing} by {who} is {m}", ("permitted", "forbidden", "required")),
)

_ASK = (
    "What rule applies if {who} plans to {act}?",
    "What do these rules say about {who} choosing to {act}?",
    "What is the status of a decision by {who} to {act}?",
    "How do the provisions treat {doing} by {who}?",
    "Under these terms, how is a plan by {who} to {act} classified?",
    "For {who}, what does this text establish about {doing}?",
)


def _doing(act):
    verb, rest = act.split(" ", 1)
    stem = {"trim": "trimm", "scan": "scann"}.get(verb, verb.removesuffix("e"))
    return stem + "ing " + rest


def _sentence(who, action, status, form):
    template, terms = _FORMS[form]
    text = template.format(who=who, act=action, doing=_doing(action), m=terms[status])
    return text[:1].upper()+text[1:]+"."


def _spec(kind, i, j, k):
    # Numeric keys represent a subject, an act and a modality.
    if kind == "cross_gap":
        return [(0,0,i),(1,1,j),(2,2,k)], [(0,0),(1,1),(0,1),(1,0)]
    if kind == "swap":
        return [(0,0,i),(1,0,j),(2,1,k)], [(0,0),(1,0)]
    if kind == "same_action":
        return [(0,0,i),(1,0,j),(2,0,k)], [(0,0),(1,0),(2,0),(3,0)]
    if kind == "same_actor":
        return [(0,0,i),(0,1,j),(0,2,k)], [(0,0),(0,1),(0,2),(0,3)]
    if kind == "conflict_repeat":
        return [(0,0,1),(1,1,i),(0,0,0 if k != 1 else 2),(2,2,j),(1,1,i)], [
            (0,0),(1,1),(2,2),(0,1)]
    if kind == "irrelevant":
        return [(0,0,i),(1,1,j),(2,2,k),(3,2,i)], [(0,0),(1,1),(2,0),(3,1)]
    if kind == "similar_names":
        return [(0,0,i),(1,0,j),(0,1,k),(1,1,i)], [(0,0),(1,0),(0,1),(1,1)]
    if kind == "order":
        return [(0,0,i),(1,1,j),(0,1,k),(2,0,i)], [(0,0),(1,1)]
    raise ValueError(kind)


def _group(kind, number):
    h = _KINDS.index(kind)
    rng = Random(45037 + 100*h + number)
    names = list(_PARTIES[number])
    if kind != "similar_names" and number % 3 != 0:
        names[1], names[2] = names[2], names[1]
    if (number+h) % 2:
        names[0], names[1] = names[1], names[0]
    acts = _ACTIONS[(number+2*h) % len(_ACTIONS)]
    i = (number+h) % 3
    j = (i+1+(number//3)%2) % 3
    specs, queries = _spec(kind, i, j, 3-i-j)
    rng.shuffle(queries)
    ask = _ASK[(number+h)%3 if number < 5 else (number+h)%len(_ASK)]
    forms = [(0 if number < 5 else 1+(number+h)%3 if number < 10
              else 2+(number+2*pos+h)%7) for pos in range(len(specs))]
    if kind == "conflict_repeat" and number%2 == 0:
        forms[4] = (forms[1]+1) % len(_FORMS)
    clauses = [(s,a,m,_sentence(names[s],acts[a],m,form))
               for (s,a,m),form in zip(specs,forms,strict=True)]
    indices = list(range(len(clauses)))
    rng.shuffle(indices)
    versions = [[clauses[p] for p in indices]]
    if kind == "swap":
        flipped = list(clauses)
        for pos in (0,1):
            s,a,_,_ = clauses[pos]
            m = clauses[1-pos][2]
            flipped[pos] = (s,a,m,_sentence(names[s],acts[a],m,forms[pos]))
        versions.append([flipped[p] for p in indices])
    elif kind == "order":
        versions.append(versions[0][1:]+versions[0][:1])

    for version in versions:
        passage = " ".join(sentence for _,_,_,sentence in version)
        for subject, action in queries:
            question = ask.format(who=names[subject],act=acts[action],doing=_doing(acts[action]))
            found = {p:m for p,(s,a,m,_) in enumerate(version,1)
                     if (s,a) == (subject,action)}
            answers = set(found.values())
            status = _LABELS[next(iter(answers))] if len(answers) == 1 else "unknown"
            yield dict(id=f"blind04-{kind}-{number+1:02d}",category=kind,passage=passage,
                       question=question,label=status,sources=list(found))


def cases():
    return [row for kind in _KINDS for index in range(15) for row in _group(kind,index)]


def _check():
    # Reconstruct each key from rendered text alone, independently of _spec.
    rows = cases()
    assert len({(r["passage"], r["question"]) for r in rows}) == len(rows) == 480
    assert Counter(r["label"] for r in rows) == Counter({y:120 for y in (*_LABELS,"unknown")})
    assert Counter(r["category"] for r in rows) == Counter({k:60 for k in _KINDS})
    assert len(set(r["id"] for r in rows)) == 120
    names = [name for roster in _PARTIES for name in roster]
    acts = [act for scene in _ACTIONS for act in scene]
    for _, members in groupby(rows, key=lambda r:r["id"]):
        group = list(members)
        assert len(group)==4
        kind = group[0]["category"]
        if kind in ("swap","order"):
            for x,y in zip(group[:2],group[2:],strict=True):
                assert x["question"]==y["question"] and x["passage"]!=y["passage"]
                assert (x["label"]==y["label"]) == (kind=="order")
                if kind=="order":
                    assert x["sources"]!=y["sources"]
        if kind=="conflict_repeat":
            assert sorted(len(r["sources"]) for r in group)==[0,1,2,2]
        for row in group:
            text = row["passage"]
            q = row["question"]
            sentences = text[:-1].split(". ")
            assert 2<=len(sentences)<=5 and text.count(".")==len(sentences)
            assert q.endswith("?") and q.count("?")==1 and text.endswith(".")
            assert len((text+" "+q).split())<=150
            person, = [n for n in names if n in q]
            act, = [a for a in acts if a in q or _doing(a) in q]
            citations = []
            verdicts = set()
            for index, sentence in enumerate(sentences,1):
                s = sentence.lower()
                if not (person in sentence and (act in s or _doing(act) in s)):
                    continue
                citations.append(index)
                if any(w in s for w in ("may not", "must not", "not permitted",
                                         "forbid", "prohibited")):
                    verdicts.add("prohibited")
                elif any(w in s for w in ("must", "shall", "requir", "obliges", "duty",
                                           "compulsory", "mandatory")):
                    verdicts.add("required")
                else:
                    assert any(w in s for w in ("may", "allowed", "permit", "free to",
                                                "authorizes", "permission", "optional", "permissible"))
                    verdicts.add("permitted")
            assert citations == row["sources"]
            assert row["label"] == (next(iter(verdicts)) if len(verdicts)==1 else "unknown")
    print(len(rows), len(set(r["id"] for r in rows)), Counter(r["label"] for r in rows))


if __name__=="__main__":
    _check()
