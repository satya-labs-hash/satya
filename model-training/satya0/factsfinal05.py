"""Independent 0.5b test. Only the stated rules and facts count.

Every row is a standalone input. A group's rows change the actor, the act,
an applicable circumstance, or the text of a provision. A rule's exception
alone is insufficient to establish a new permission, duty or prohibition.
"""
from route04 import MARK


def cases(root):
    del root
    data = []
    p, d, b, u = "permitted", "required", "prohibited", "unknown"

    def quartet(topic, slug, rule, question, rows):
        assert len(rows) == 4 and len({row[2] for row in rows}) > 1
        for facts, query, key, cites in rows:
            text = " ".join(x for x in (rule, facts) if x)
            sentences = MARK.split(text)
            assert all(s.endswith(".") for s in sentences)
            assert all(0 < i <= len(sentences) for i in cites)
            assert (key == u) == (len(cites) == 0)
            assert list(cites) == sorted(set(cites))
            assert (query or question).endswith("?")
            data.append(dict(id="final05-" + slug, category=topic, passage=text,
                             question=query or question, label=key, sources=list(cites)))

    quartet("actor_identity", "orchestra",
            "The conductor shall give the opening cue. The soloist is forbidden to give the opening cue.",
            "Under the instructions, how is Ren giving the opening cue classified?", [
                ("Ren is the conductor. Peyton is the soloist.", "", d, (1, 3)),
                ("Peyton is the conductor. Ren is the soloist.", "", b, (2, 4)),
                ("Ren chose the conductor. Peyton is the soloist.", "", u, ()),
                ("Peyton is the conductor. Ren is the soloist.",
                 "Under the instructions, how is Peyton giving the opening cue classified?", d, (1, 3)),
            ])
    quartet("actor_identity", "council",
            "An observer is not allowed to move an amendment. A delegate has permission to move an amendment.",
            "Which provision governs Imani moving an amendment?", [
                ("Imani is a delegate. Luis is an observer.", "", p, (2, 3)),
                ("Luis is a delegate. Imani is an observer.", "", b, (1, 4)),
                ("Imani accompanied an observer. Luis is a delegate.", "", u, ()),
                ("Luis is an observer. Imani is a delegate.",
                 "How does the text treat Luis moving an amendment?", b, (1, 3)),
            ])
    quartet("actor_identity", "bakery",
            "The night baker must prepare the starter. The day baker may prepare the starter.",
            "What rule applies to Jules preparing the starter?", [
                ("Noor is the night baker. Jules is the day baker.", "", p, (2, 4)),
                ("Noor is the day baker. Jules is the night baker.", "", d, (1, 4)),
                ("Noor is the day baker. Jules interviewed the night baker.", "", u, ()),
                ("Jules is the day baker. Noor is the night baker.",
                 "What rule applies to Noor preparing the starter?", d, (1, 4)),
            ])
    quartet("actor_identity", "games",
            "Only the following rules have been supplied. A scorekeeper is barred from entering the draw. "
            "A contestant is entitled to enter the draw.",
            "What standing does Robin have to enter the draw?", [
                ("Robin is a scorekeeper. Taylor is a contestant.", "", b, (2, 4)),
                ("Robin is a contestant. Taylor is a scorekeeper.", "", p, (3, 4)),
                ("Robin is a sponsor. Taylor is a scorekeeper.", "", u, ()),
                ("Robin is a contestant. Taylor is a scorekeeper.",
                 "What standing does Taylor have to enter the draw?", b, (2, 5)),
            ])

    quartet("condition", "printshop",
            "A customer may collect a print once its ink is dry. While its ink is wet, a customer must not collect it.",
            "How does the notice treat a customer collecting the oval print?", [
                ("The ink on the oval print is wet. The ink on the square print is dry.", "", b, (2, 3)),
                ("The ink on the square print is wet. The ink on the oval print is dry.", "", p, (1, 4)),
                ("The paper of the oval print is dry. The ink on the square print is wet.", "", u, ()),
                ("The ink on the square print is dry. The ink on the oval print is wet.",
                 "How does the notice treat a customer collecting the square print?", p, (1, 3)),
            ])
    quartet("condition", "aquarium",
            "The aquarist shall replace the filter if both indicators glow.",
            "What does the procedure say about the aquarist replacing the filter?", [
                ("The upper indicator glows. The lower indicator also glows. These are the only two indicators.",
                 "", d, (1, 2, 3, 4)),
                ("Only one indicator glows.", "", u, ()),
                ("Neither indicator glows.", "", u, ()),
                ("Both indicators glow. The tank is empty.", "", d, (1, 2)),
            ])
    quartet("condition", "dues",
            "An intern who has completed induction may claim a stipend. "
            "An intern who has not completed induction may not claim a stipend.",
            "How is this intern claiming a stipend treated?", [
                ("This intern has completed induction.", "", p, (1, 3)),
                ("This intern has not completed induction.", "", b, (2, 3)),
                ("This intern's mentor has completed induction.", "", u, ()),
                ("This intern has completed induction.",
                 "What does the policy say about this intern claiming a pension?", u, ()),
            ])
    quartet("condition", "cashbox",
            "A teller must count the coins again if the balance is wrong or the count is disputed.",
            "How does the procedure classify the teller counting the coins again?", [
                ("The balance is correct. The count is disputed.", "", d, (1, 3)),
                ("The balance is wrong. The count is undisputed.", "", d, (1, 2)),
                ("The count is undisputed. The balance is correct.", "", u, ()),
                ("The balance was reviewed. The teller is new.", "", u, ()),
            ])

    quartet("exception", "voyage",
            "Except for relief pilots, all pilots must sign the voyage log.",
            "How does the rule apply to this pilot signing the voyage log?", [
                ("This pilot is a relief pilot.", "", u, ()),
                ("This pilot is not a relief pilot.", "", d, (1, 2)),
                ("This pilot is a relief pilot. Relief pilots may sign the voyage log voluntarily.",
                 "", p, (2, 3)),
                ("A relief pilot spoke to this pilot.", "", u, ()),
            ])
    quartet("exception", "ceramics",
            "Trainees are prohibited from loading the kiln unless a tutor is present.",
            "How does the text classify a trainee loading the kiln now?", [
                ("No tutor is present.", "", b, (1, 2)),
                ("A tutor is present.", "", u, ()),
                ("A tutor is present. A trainee may load the kiln while a tutor is present.", "", p, (2, 3)),
                ("The tutor expects to arrive this afternoon.", "", u, ()),
            ])
    quartet("exception", "badges",
            "The badge rule requires staff to display a badge, except backstage. "
            "Backstage, staff are forbidden to display a badge.",
            "What applies to this staff member displaying a badge here?", [
                ("This location is backstage.", "", b, (2, 3)),
                ("This location is not backstage.", "", d, (1, 3)),
                ("This location has a door leading backstage.", "", u, ()),
                ("This location is backstage.",
                 "What applies to this staff member displaying a wristband here?", u, ()),
            ])
    quartet("exception", "weather",
            "Campers may light a stove outdoors except on days of extreme heat.",
            "How does the guidance treat campers lighting a stove outdoors today?", [
                ("Today is a day of extreme heat.", "", u, ()),
                ("Today is not a day of extreme heat.", "", p, (1, 2)),
                ("Yesterday was a day of extreme heat.", "", u, ()),
                ("Today is a day of extreme heat. On days of extreme heat campers must not light a stove outdoors.",
                 "", b, (2, 3)),
            ])

    quartet("negation_scope", "binding", "",
            "How is the binder stamping the spine classified?", [
                ("The binder need not stamp the spine.", "", u, ()),
                ("The binder is not authorized to stamp the spine and is expressly forbidden to do so.", "", b, (1,)),
                ("The binder may choose whether to stamp the spine.", "", p, (1,)),
                ("The binder must stamp the spine, not the cover.", "", d, (1,)),
            ])
    quartet("negation_scope", "caption",
            "A host shall announce the title but shall not announce the price. "
            "A host may announce the artist's name.",
            "What does the script say about a host announcing the title?", [
                ("", "", d, (1,)),
                ("", "What does the script say about a host announcing the price?", b, (1,)),
                ("", "What does the script say about a host announcing the artist's name?", p, (2,)),
                ("", "What does the script say about a host announcing the venue?", u, ()),
            ])
    quartet("negation_scope", "receiver", "",
            "What does the direction say about a listener tuning the receiver?", [
                ("No listener shall tune the receiver.", "", b, (1,)),
                ("No listener has a duty to tune the receiver.", "", u, ()),
                ("Each listener shall tune the receiver without assistance.",
                 "How is a listener tuning the receiver without assistance treated?", d, (1,)),
                ("Tuning the receiver is a matter of personal choice for each listener.", "", p, (1,)),
            ])
    quartet("negation_scope", "relay",
            "A competitor may carry a baton but may not carry a flag. "
            "Marshals must carry a flag.",
            "How does the instruction treat a competitor carrying a baton?", [
                ("", "", p, (1,)),
                ("", "How does the instruction treat a competitor carrying a flag?", b, (1,)),
                ("", "How does the instruction treat a marshal carrying a flag?", d, (2,)),
                ("", "How does the instruction treat a marshal carrying a baton?", u, ()),
            ])

    quartet("fact_relevance", "bus",
            "A shuttle driver shall stop at an occupied shelter. A shuttle driver may bypass an empty shelter.",
            "How is a shuttle driver stopping at the east shelter treated?", [
                ("The east shelter is occupied. The west shelter is empty.", "", d, (1, 3)),
                ("The east shelter is empty. The west shelter is occupied.",
                 "How is a shuttle driver bypassing the east shelter treated?", p, (2, 3)),
                ("The west shelter is occupied. The east shelter was painted.", "", u, ()),
                ("The east shelter is occupied. The west shelter is empty.",
                 "How is a shuttle driver bypassing the west shelter treated?", p, (2, 4)),
            ])
    quartet("fact_relevance", "racks",
            "A customer may remove a bicycle with a white tag. "
            "A customer is forbidden to remove a bicycle with a black tag.",
            "What does the policy say about a customer removing bicycle seven?", [
                ("Bicycle seven has a black tag. Bicycle nine has a white tag.", "", b, (2, 3)),
                ("Bicycle nine has a black tag. Bicycle seven has a white tag.", "", p, (1, 4)),
                ("Bicycle seven has a white frame. Bicycle nine has a black tag.", "", u, ()),
                ("Bicycle seven has a white tag. Bicycle nine has a black tag.",
                 "What does the policy say about a customer removing bicycle nine?", b, (2, 4)),
            ])
    quartet("fact_relevance", "studio",
            "A producer may replay a recording if the singer has consented. "
            "Where the singer has refused consent, a producer shall not replay the recording.",
            "How is a producer replaying this recording classified?", [
                ("The singer has consented. The pianist has refused consent.", "", p, (1, 3)),
                ("The pianist has consented. The singer has refused consent.", "", b, (2, 4)),
                ("The pianist has consented. The singer has been contacted.", "", u, ()),
                ("The pianist has consented. The singer has refused consent.",
                 "How is a producer deleting this recording classified?", u, ()),
            ])
    quartet("fact_relevance", "priority",
            "For a priority order, the packer must include a tracking slip. "
            "For a standard order, the packer may include a tracking slip.",
            "What is the status of the packer including a tracking slip in order eight?", [
                ("Order eight is a standard order. Order ten is a priority order.", "", p, (2, 3)),
                ("Order ten is a standard order. Order eight is a priority order.", "", d, (1, 4)),
                ("Order eight is on the priority desk. Order ten is a standard order.", "", u, ()),
                ("Order eight is a standard order. Order ten is a priority order.",
                 "How is the packer including a tracking slip in order ten classified?", d, (1, 4)),
            ])
    assert len({row["id"] for row in data}) == 20
    assert len(data) == len({(row["passage"], row["question"]) for row in data}) == 80
    return data
