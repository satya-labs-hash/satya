"""Fictional two-party rules, tested with short direct and indirect follow-ups."""


_SCENES = (
    ("Ada", "Otis", "turn on the fountain"),
    ("Dara", "Jacob", "draw the curtain"),
    ("Priya", "Fred", "take the canoe"),
    ("Luis", "Rita", "print the tickets"),
    ("Ahmed", "Rosa", "use the oven"),
    ("Greta", "Theo", "close the shop"),
    ("Ethan", "Clara", "serve the cake"),
    ("Vera", "Hugo", "hang the banner"),
    ("Marcel", "Jade", "open the safe"),
    ("Omar", "Wendy", "drive the van"),
    ("Eli", "Keira", "book the cabin"),
    ("Faye", "Zane", "wear the badge"),
    ("Susan", "Oscar", "post the results"),
    ("Tara", "George", "change the schedule"),
    ("Arun", "Sally", "light the candles"),
    ("Stella", "Mark", "paint the wall"),
    ("Joel", "Esme", "use the camera"),
    ("Mabel", "Lars", "choose the music"),
    ("Noah", "Ruby", "sign the letter"),
    ("Holly", "Basil", "open the window"),
    ("Jules", "Sofia", "take a photograph"),
    ("Victor", "Paula", "move the table"),
    ("Denis", "Irma", "rent the studio"),
    ("Nina", "Bruno", "hand out the flyers"),
    ("Eric", "Beth", "pick the flowers"),
    ("Ines", "Keith", "borrow the drill"),
    ("Leah", "Gavin", "edit the recording"),
    ("Peter", "Amina", "park in the yard"),
    ("Cora", "Milan", "collect the ballots"),
    ("Dana", "Felix", "adjust the lights"),
    ("Mona", "Ravi", "make the announcement"),
    ("Hana", "Jason", "sell the posters"),
)

_VERBS = (
    ("may", "must not"),
    ("is permitted to", "is forbidden to"),
    ("is allowed to", "is not allowed to"),
    ("has permission to", "does not have permission to"),
)

_FOLLOWUPS = (
    ("{who} wants to {act}. May they?", "May {who}?"),
    ("{who} intends to {act}. Can they?", "Can {who}?"),
    ("{who} asks to {act}. Request allowed?", "What about {who}?"),
    ("{who} plans to {act}. Action permitted?", "For {who}?"),
)


def cases():
    rows = []
    for index, (first, second, act) in enumerate(_SCENES):
        style = index % 4
        block = index // 4
        names = (first, second)
        allow = (block % 2) ^ (block // 4)
        order = (0, 1) if block < 4 else (1, 0)
        verbs = _VERBS[(style + block) % 4]
        rule = " ".join(f"{name} {verbs[int(i != allow)]} {act}."
                        for i, name in enumerate(names))
        for category, form in zip(("indirect", "explicit"), _FOLLOWUPS[style]):
            rows.append({
                "id": f"context02-{category}-{index:02d}",
                "category": category,
                "prompt": [rule + " " + form.format(who=names[i], act=act) for i in order],
                "label": ["permitted" if i == allow else "prohibited" for i in order],
            })
    return rows
