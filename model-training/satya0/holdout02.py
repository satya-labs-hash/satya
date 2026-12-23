"""Sealed English reading test. All names, policies and permissions are fictional.

Two consecutive rows share a setting. Each row asks about both subjects
under the same policy. The second row reverses only their permissions.
"""

from collections import Counter


# Keep each subject literally identical in both the rule and the question.
# Each form is applied to four settings from each of the four name families.
_FORMS = (
    (
        "Under the new rule, {a} {x} {act} and {b} {y} {act}. "
        "What does the rule say about whether {who} can {act}?",
        "may", "must not",
    ),
    (
        "The written policy {x} {a} to {act}. It {y} {b} to {act}. "
        "How does this policy treat a request by {who} to {act}?",
        "allows", "forbids",
    ),
    (
        "For this event, {a} {x} to {act}, whereas {b} {y} to {act}. "
        "Does the event policy permit or prohibit the decision by {who} to {act}?",
        "is free", "is expressly forbidden",
    ),
    (
        "The committee {x} {a} permission to {act} and {y} {b} permission to {act}. "
        "Is it permissible for {who} to {act} under that ruling?",
        "grants", "denies",
    ),
    (
        "The terms state that {a} {x} {act}. In contrast, {b} {y} {act}. "
        "Which restriction or permission applies if {who} wants to {act}?",
        "is authorized to", "is not allowed to",
    ),
    (
        "According to the notice, it is {x} for {a} to {act}. "
        "It is {y} for {b} to {act}. "
        "What is the status of a plan by {who} to {act}?",
        "permissible", "prohibited",
    ),
    (
        "In this district, {a} {x} to {act}. The same ordinance says {b} {y} to {act}. "
        "What does the ordinance say about the right of {who} to {act}?",
        "has the option", "is strictly forbidden",
    ),
    (
        "The board has ruled that {a} {x} {act}, but {b} {y} {act}. "
        "Under the ruling, may {who} {act}?",
        "may choose to", "may not",
    ),
)


_SETTINGS = {
    "people": (
        ("Mae Sutton", "Ira Wells", "issue guest badges"),
        ("Yuki Hara", "Jon Beard", "pick the opening song"),
        ("Paola Rios", "Kit Lake", "paint the gate"),
        ("Ruth Carver", "Nico Shea", "number the exhibits"),
        ("Isaac Rowan", "Uma Malik", "move the benches"),
        ("Aiden Shaw", "Liv Dent", "unlock the east door"),
        ("Tomoko Ito", "Jo Bell", "choose the meeting date"),
        ("Dev Rao", "Nora Valdez", "mail the notices"),
        ("Mara Pike", "Cal Francis", "change the venue"),
        ("Ben Yu", "Leona Page", "sell refreshments"),
        ("Mina Cheng", "Art Burke", "take photographs"),
        ("Tess Klein", "Samir Roy", "hand out programs"),
        ("Ronan Grey", "Fay Wu", "record the speeches"),
        ("Alma Drew", "Noah Vogel", "check the tickets"),
        ("Vic Cruz", "Beth Reed", "invite the finalists"),
        ("Omar Nouri", "Priya Moon", "design the medals"),
        ("Ana Paredes", "Sky Hansen", "move the piano"),
        ("Sal Voss", "Ivy Long", "use the rehearsal room"),
        ("Aki Yoshida", "Neil Tan", "sign the booking form"),
        ("Lydia Palmer", "Ari Dean", "adjust the spotlight"),
        ("Kaya Lyon", "Eli Wong", "reserve the balcony"),
        ("Troy Sims", "Dina Hahn", "edit the invitation"),
        ("Cleo Murray", "Kim Choi", "replace the locks"),
        ("Zane Ross", "Sara Noor", "post the schedule"),
        ("Len Grant", "Pia Lane", "use the loading bay"),
        ("Theo Banks", "Rosa Iqbal", "install a bike rack"),
        ("Ada Lopez", "Ian Kim", "rent a booth"),
        ("Imani Cole", "Leo Brook", "name the square"),
        ("Kai Ortiz", "Stella Finch", "withdraw the entry"),
        ("Bo Costa", "Elsa Kemp", "approve the menu"),
        ("Remy Ford", "Jill Patel", "take a practice run"),
        ("Willa Knox", "Nils Costa", "sign the receipt"),
    ),
    "organizations": (
        ("Elmstone Press", "Fieldglass Media", "print the handbook"),
        ("Eastwind Transit", "Blue Oak Travel", "run the night bus"),
        ("Riverfall Studio", "Iris Hill Films", "film the concert"),
        ("Cloud Pier Freight", "Rosebay Cargo", "unload the crates"),
        ("Brookline Circle", "Westgate Forum", "host the talks"),
        ("Kettle Park Trust", "Wharfside Fund", "collect donations"),
        ("Shore Lane Arts", "Oldpine Theatre", "book the stage"),
        ("Sunledge Hardware", "Rain Arc Tools", "supply the drills"),
        ("Seafield Association", "Mossland Club", "use the pavilion"),
        ("Amber Ridge Works", "Silver Dock Design", "build the stands"),
        ("Heather Park News", "Open Coast Radio", "broadcast the finals"),
        ("Echo Quarry Bakery", "Dune Side Kitchen", "serve lunch"),
        ("Foxgrove Library", "Spruce Mill Museum", "publish the scans"),
        ("Quarry Light Data", "Pine Harbor Records", "archive the returns"),
        ("Birchline Audio", "Clear Cove Sound", "operate the speakers"),
        ("First Lantern Events", "Bright Alley Catering", "hire the hall"),
        ("Cedar Mill Garden", "Reed Lane Nursery", "supply the trees"),
        ("Hollow Creek Books", "Marble Yard Editions", "reprint the atlas"),
        ("Glass Peak Lodge", "North Trail Camp", "provide accommodation"),
        ("Palmer Mill Works", "Quaygate Systems", "service the lifts"),
        ("Willow Path School", "Golden Heath Academy", "organize a parade"),
        ("Cotton Lane Council", "Little Pine Union", "lease the field"),
        ("Cobalt Lake Sports", "Springgate Fitness", "sell pool passes"),
        ("Cloudgate Couriers", "Hawk River Parcel", "deliver the ballots"),
        ("Harbor Birch Trading", "Olive Valley Market", "sell produce"),
        ("Fern Square Foods", "Purple Mill Dairy", "use the cold store"),
        ("Lark Cove Line", "Temple Bay Transit", "operate a ferry"),
        ("Briar Lane Energy", "Westbrook Lighting", "install street lamps"),
        ("Hearth Gate Supply", "Auburn Sign Studio", "replace the signs"),
        ("Vista Hill Arena", "Huxley Vale Park", "offer guided tours"),
        ("Pearl Yard Repairs", "Sparrow Point Works", "maintain the bridge"),
        ("Hillside Craft Guild", "Meadow Rock Studio", "borrow the kiln"),
    ),
    "coined": (
        ("Yevnor", "Quavix", "amend the log"),
        ("Orrava", "Heltuin", "use the spare desk"),
        ("Vantelu", "Korzam", "reopen the session"),
        ("Drellix", "Fysora", "access the vault"),
        ("Worvek", "Plenora", "choose a new title"),
        ("Rivelt", "Ganyxa", "order a replacement"),
        ("Xulmera", "Tulvok", "print a second copy"),
        ("Avunex", "Jopral", "accept the shipment"),
        ("Ozarell", "Grivena", "announce the winner"),
        ("Calvrix", "Zumado", "bring a guest"),
        ("Enquor", "Tivril", "enter the control room"),
        ("Venqara", "Mollux", "collect the trophy"),
        ("Nuvren", "Falvori", "sort the entries"),
        ("Sildrox", "Amevra", "display the banner"),
        ("Orlyxa", "Wemric", "sell the recording"),
        ("Kinazu", "Rethvyn", "open the parcel"),
        ("Zyvran", "Pelnux", "amend the seating plan"),
        ("Glavori", "Harnixa", "use a scanner"),
        ("Alquero", "Nevrix", "raise the flag"),
        ("Dolvune", "Kavora", "start the timer"),
        ("Mavlux", "Izzera", "leave through the tunnel"),
        ("Volnex", "Syrulo", "order spare keys"),
        ("Plevion", "Zonkar", "enter the gallery"),
        ("Urvala", "Xebric", "distribute the map"),
        ("Selnix", "Torvila", "rent the warehouse"),
        ("Wenrik", "Ulbrex", "reserve two spaces"),
        ("Zirevo", "Korlyx", "board the tram"),
        ("Fenlira", "Jorviksa", "install a camera"),
        ("Nalvero", "Qivrox", "submit a drawing"),
        ("Braxune", "Omvila", "change the route"),
        ("Yodrux", "Ravelna", "test the alarm"),
        ("Cavorin", "Uzleth", "inspect the seals"),
    ),
    "roles": (
        ("the evening porter", "the duty manager", "hold the spare key"),
        ("the visiting scholar", "the collections librarian", "copy the notes"),
        ("the event sponsor", "the local organizer", "choose the caterer"),
        ("the flight instructor", "the trainee pilot", "change the course"),
        ("the museum guide", "the senior curator", "open the case"),
        ("the volunteer driver", "the dispatch clerk", "select the pickup point"),
        ("the ticket seller", "the usher on duty", "admit late arrivals"),
        ("the parade marshal", "the lead musician", "delay the start"),
        ("the production assistant", "the stage director", "move the curtains"),
        ("the senior steward", "the visiting captain", "use the upper deck"),
        ("the master carpenter", "the site foreman", "borrow the saw"),
        ("the club secretary", "the registration officer", "sign up new members"),
        ("the resident artist", "the guest designer", "use the printing press"),
        ("the hall attendant", "the chess coach", "reserve the front row"),
        ("the visiting referee", "the home captain", "request a replay"),
        ("the audio technician", "the guest lecturer", "mute the microphone"),
        ("the school principal", "the sports coordinator", "close the gym"),
        ("the passenger liaison", "the station agent", "sell day passes"),
        ("the records clerk", "the archive director", "approve a loan"),
        ("the tour leader", "the park ranger", "open the trail"),
        ("the library assistant", "the magazine editor", "upload the index"),
        ("the head gardener", "the grounds keeper", "remove the hedge"),
        ("the safety inspector", "the building supervisor", "close the stairway"),
        ("the market operator", "the shift supervisor", "relocate a stall"),
        ("the lane inspector", "the course marshal", "move the barriers"),
        ("the department chair", "the guest instructor", "use the lecture hall"),
        ("the housing officer", "the maintenance chief", "enter the attic"),
        ("the design consultant", "the project lead", "name the building"),
        ("the election observer", "the polling clerk", "handle the forms"),
        ("the news editor", "the staff writer", "release the interview"),
        ("the workshop leader", "the guest speaker", "bring an assistant"),
        ("the bus conductor", "the depot manager", "open the rear gate"),
    ),
}


def cases():
    rows = []
    for family_index, (family, settings) in enumerate(_SETTINGS.items()):
        for i, (a, b, act) in enumerate(settings):
            form, block = divmod(i, 4)
            pattern, positive, negative = _FORMS[form]
            if (form + family_index + (block >> 1) + (block & 1)) % 2:
                a, b = b, a
            questions = (a, b) if block % 2 == 0 else (b, a)
            for turn in (0, 1):
                allowed = (a, b)[(block >> 1) ^ turn]
                x, y = (positive, negative) if allowed == a else (negative, positive)
                prompts = [pattern.format(a=a, b=b, x=x, y=y, act=act, who=who)
                           for who in questions]
                rows.append({"id": f"sealed02-{family}-{i:02d}-{turn}",
                             "category": f"wording-{form + 1:02d}",
                             "prompt": prompts,
                             "label": ["permitted" if who == allowed else "prohibited"
                                       for who in questions]})
    return rows


def _check():
    rows = cases()
    assert len(rows) == 256 and len({row["id"] for row in rows}) == len(rows)
    prompts = [p for row in rows for p in row["prompt"]]
    assert len(set(prompts)) == 512 and max(len(p.split()) for p in prompts) <= 60
    assert Counter(row["category"] for row in rows) == {
        f"wording-{index:02d}": 32 for index in range(1, 9)}
    for family, settings in _SETTINGS.items():
        assert len(settings) == 32
        for form in range(8):
            balance = Counter()
            for i in range(4*form, 4*form+4):
                a, b, act = settings[i]
                first, second = [r for r in rows if r["id"].startswith(f"sealed02-{family}-{i:02d}-")]
                assert first["label"] == second["label"][::-1]
                for row in (first, second):
                    assert set(row["label"]) == {"permitted", "prohibited"}
                    p, q = row["prompt"]
                    assert p.count(act) == q.count(act) == 3
                    assert p.count(a) + p.count(b) == q.count(a) + q.count(b) == 3
                    who, other = (a, b) if p.count(a) == 2 else (b, a)
                    assert q == other.join(p.rsplit(who, 1))
                    placed_first = p.index(who) < p.index(other)
                    balance[placed_first, row["label"][0], row is first] += 1
            assert len(balance) == 8 and set(balance.values()) == {1}


if __name__ == "__main__":
    _check()
