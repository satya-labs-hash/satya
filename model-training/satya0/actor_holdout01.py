"""Independent two-actor tests. Every policy in this file is fictional.

Two adjacent rows form one group. Keep the actors in place, exchange their
permissions, then ask both questions again. Score the four answers together.
"""


# Each pattern supplies optional and forbidden verb phrases. A single
# substitution in the question changes the person whose act is assessed.
_FORMS = {
    "notice": (
        "A notice says the {first} {one} {act}. The {second} {two} {act}. "
        "How does the notice treat the decision of the {who} to {act}?",
        "may",
        "may not",
    ),
    "code": (
        "Under the local code, the {first} {one} to {act}, "
        "while the {second} {two} to {act}. "
        "What does the code say about whether the {who} can {act}?",
        "is allowed",
        "is not allowed",
    ),
    "instructions": (
        "The instructions {one} the {first} to {act}. "
        "They {two} the {second} to {act}. "
        "What is the status of a request by the {who} to {act}?",
        "allow",
        "forbid",
    ),
    "discretion": (
        "The {first} {one} {act}. The {second} {two} {act}. "
        "Under these terms, how is it classified if the {who} decides to {act}?",
        "is free to",
        "is forbidden to",
    ),
    "sign": (
        "The sign reads, 'The {first} {one} {act}. The {second} {two} {act}.' "
        "According to the sign, what is the rule for the {who} wishing to {act}?",
        "has permission to",
        "has no permission to",
    ),
    "authority": (
        "The board {one} the {first} permission to {act} "
        "and {two} the {second} permission to {act}. "
        "How did the board rule on whether the {who} may {act}?",
        "grants",
        "denies",
    ),
    "choice": (
        "In this arrangement the {first} {one} {act}. "
        "The {second} {two} {act}. "
        "How does the arrangement apply if the {who} wants to {act}?",
        "has the option to",
        "must not",
    ),
    "license": (
        "The {first} {one} {act}. By contrast, the {second} {two} {act}. "
        "What is the rule on a proposal by the {who} to {act}?",
        "is authorized to",
        "is expressly forbidden to",
    ),
}


_SCENES = (
    ("steward", "painter", "unlock the cabin"),
    ("farmer", "miller", "use the wagon"),
    ("ranger", "tourist", "light a fire"),
    ("plumber", "mason", "move the ladder"),
    ("pilot", "nurse", "open the hatch"),
    ("baker", "butcher", "reserve the stall"),
    ("coach", "referee", "cancel the match"),
    ("driver", "porter", "return the keys"),
    ("editor", "photographer", "publish the portrait"),
    ("cook", "waiter", "change the menu"),
    ("sailor", "diver", "borrow the rope"),
    ("scout", "captain", "choose the campsite"),
    ("mayor", "clerk", "sign the invitation"),
    ("minister", "delegate", "speak at the opening"),
    ("student", "tutor", "keep the workbook"),
    ("janitor", "guard", "ring the bell"),
    ("maker", "trader", "set the price"),
    ("banker", "cashier", "release the deposit"),
    ("weaver", "tailor", "cut the cloth"),
    ("principal", "teacher", "reschedule the test"),
    ("organizer", "musician", "invite a guest"),
    ("librarian", "visitor", "use the scanner"),
    ("host", "speaker", "start the discussion"),
    ("builder", "surveyor", "mark the boundary"),
    ("voter", "candidate", "view the tally"),
    ("trainer", "rider", "take the horse outside"),
    ("designated driver", "mechanic", "start the engine"),
    ("accountant", "treasurer", "inspect the ledger"),
    ("judge", "contestant", "request a replay"),
    ("scholar", "printer", "make a copy"),
    ("harbor master", "fisher", "use the dock"),
    ("chemist", "assistant", "move the sample"),
    ("actor", "producer", "read the script aloud"),
    ("miner", "foreman", "operate the lift"),
    ("resident", "architect", "enter the courtyard"),
    ("keeper", "guide", "feed the animals"),
    ("sponsor", "runner", "select a race number"),
    ("technician", "observer", "adjust the lens"),
    ("composer", "singer", "record the song"),
    ("buyer", "broker", "collect the package"),
    ("tenant", "caretaker", "plant a tree"),
    ("pupil", "secretary", "use the copier"),
    ("custodian", "officer", "replace the lock"),
    ("patient", "consultant", "bring a companion"),
    ("member", "director", "call a meeting"),
    ("auditor", "manager", "read the invoice"),
    ("collector", "dealer", "offer the vase for sale"),
    ("seller", "carrier", "change the delivery time"),
    ("supplier", "contractor", "order spare parts"),
    ("receptionist", "supervisor", "book the hall"),
    ("president", "chair", "set the agenda"),
    ("doctor", "paramedic", "use the radio"),
    ("applicant", "adviser", "withdraw the form"),
    ("agent", "owner", "show the apartment"),
    ("inspector", "welder", "stop the machine"),
    ("witness", "reporter", "take notes"),
    ("carpenter", "electrician", "turn on the lights"),
    ("passenger", "conductor", "close the window"),
    ("donor", "volunteer", "join the tour"),
    ("climber", "warden", "cross the ridge"),
    ("magician", "dancer", "open the performance"),
    ("lawyer", "mediator", "read the letter"),
    ("sculptor", "curator", "uncover the statue"),
    ("designer", "customer", "select the fabric"),
)


def cases():
    """Return fresh paired rows with balanced mention, query and label order."""
    rows = []
    forms = list(_FORMS.items())
    for index, (first, second, act) in enumerate(_SCENES):
        category, (pattern, allow, ban) = forms[index % len(forms)]
        block = index // len(forms)
        if block & 4:
            first, second = second, first
        questions = (second, first) if block & 1 else (first, second)
        for turn in (0, 1):
            allowed = (first, second)[((block // 2) + turn) % 2]
            one, two = (allow, ban) if allowed == first else (ban, allow)
            rows.append({
                "id": f"actor-{index + 1:02d}-{turn + 1}",
                "category": category,
                "prompt": [
                    pattern.format(first=first, second=second, one=one, two=two, act=act, who=who)
                    for who in questions
                ],
                "label": ["permitted" if who == allowed else "prohibited" for who in questions],
            })
    return rows
