"""Second fictional identity and qualification contrasts, independent of the readers.

Only the passage and question belong in an input. Each group has one operative
rule. The holder is an exact span in that rule even for an unsupported query.
Only an applicable rule and its necessary facts are cited. Neither a missing
condition nor an exception by itself establishes the contrary legal position.
"""
from collections import Counter
from hashlib import sha256
import json
from route04 import MARK


def cases(root):
    del root
    rows = []
    yes, duty, ban = "permitted", "required", "prohibited"
    frames = (
        "How does the rule treat {}?",
        "What is the status of {}?",
        "What does the passage say about {}?",
        "How is {} treated under the policy?",
        "What follows about {}?",
        "What does this text establish about {}?",
    )

    def group(category, tag, rule, holder, label, action, direct, equivalent, other, last,
              *, gap="excluded"):
        assert gap in {"missing", "excluded"}
        assert MARK.split(rule) == [rule] and rule.count(holder) == 1
        assert label in (yes, duty, ban)
        order = ("direct", "equivalent", "other", gap)
        frame = frames[(len(rows) // 4) % len(frames)]
        for i, v in enumerate((direct, equivalent, other, last)):
            # Optional supplemental facts and their one-based supporting indices.
            who, facts, sources = (v, "", (1,)) if isinstance(v, str) else v
            passage = " ".join(filter(None, (rule, facts)))
            sentences = MARK.split(passage)
            assert all(s.endswith(".") and s.strip() == s for s in sentences)
            assert tuple(sorted(set(sources))) == sources and sources[0] == 1
            assert all(1 <= k <= len(sentences) for k in sources)
            question = frame.format(who + " " + action)
            assert "  " not in question and question.count("?") == 1
            rows.append(dict(id="fiction07b-" + tag, category=category, kind=order[i],
                             passage=passage, question=question, holder=holder,
                             label=label if i < 2 else "unknown",
                             sources=list(sources) if i < 2 else []))

    group("joint_office", "tunnels",
          "The tunnel surveyor and the chief driller may jointly request a route change after an inspection.",
          "The tunnel surveyor and the chief driller", yes, "jointly requesting a route change",
          ("the tunnel surveyor and the chief driller", "The inspection is complete.", (1, 2)),
          ("the chief driller and the surveyor of the tunnel", "The inspection has concluded.", (1, 2)),
          ("the tunnel surveyor and the chief driller's assistant", "The inspection is complete.", (1,)),
          ("the tunnel surveyor and the chief driller", "The inspection has been proposed.", (1,)), gap="missing")
    group("joint_office", "lottery",
          "The elected chair and the elected secretary of the raffle committee must sign the tally together.",
          "The elected chair and the elected secretary of the raffle committee", duty, "signing the tally together",
          "the elected chair and the elected secretary of the raffle committee",
          "the elected secretary and elected chair of the raffle committee",
          "the elected chair and the elected treasurer of the raffle committee",
          "the raffle committee's elected chair and a secretary who was appointed without an election")
    group("joint_office", "studio",
          "The two owners of the studio must not jointly lease the mixing desk while the lien remains in force.",
          "The two owners of the studio", ban, "jointly leasing the mixing desk",
          ("the two owners of the studio", "The lien remains in force.", (1, 2)),
          ("both studio owners", "The lien is still effective.", (1, 2)),
          ("one studio owner and the desk technician", "The lien remains in force.", (1,)),
          ("both studio owners", "The lien was discharged yesterday.", (1,)))
    group("joint_office", "concert",
          "A concert date may be moved by the conductor and the promoter acting together if the hall is unavailable.",
          "the conductor and the promoter acting together", yes, "moving the concert date together",
          ("the conductor and the promoter", "The hall is unavailable.", (1, 2)),
          ("the promoter and the conductor", "The hall cannot be used.", (1, 2)),
          ("the promoter and the conductor's agent", "The hall is unavailable.", (1,)),
          ("the conductor and the promoter", "The booking office is checking whether the hall is available.", (1,)), gap="missing")

    group("qualified_relation", "tram",
          "The operator of the tram involved in the collision must submit a sketch.",
          "The operator of the tram involved in the collision", duty, "submitting a sketch",
          "the operator of the tram involved in the collision",
          "the person operating the tram that was in the collision",
          "the supervisor of the operator of the tram involved in the collision",
          "the operator of a tram whose involvement in the collision is not known", gap="missing")
    group("qualified_relation", "license",
          "A translator whose license was suspended by the language board may not certify a transcript.",
          "A translator whose license was suspended by the language board", ban, "certifying a transcript",
          "a translator whose license was suspended by the language board",
          "a translator who had their license suspended by the language board",
          "the language board officer who suspended the translator's license",
          "a translator whose license was never suspended")
    group("qualified_relation", "outlet",
          "The proprietor of an outlet that renewed its franchise in June may change the shop sign.",
          "The proprietor of an outlet that renewed its franchise in June", yes, "changing the shop sign",
          "the proprietor of an outlet that renewed its franchise in June",
          "the owner of a shop whose franchise was renewed in June",
          "the cashier employed by the proprietor of an outlet that renewed its franchise in June",
          "the proprietor of an outlet whose franchise renewal date is unspecified", gap="missing")
    group("qualified_relation", "plaza",
          "The design brief shall be published by the council to which the plaza was transferred.",
          "the council to which the plaza was transferred", duty, "publishing the design brief",
          "the council to which the plaza was transferred",
          "the council that received the plaza in the transfer",
          "an adviser to the council that received the plaza",
          "a council that applied for the plaza but did not receive it")

    group("name_and_office", "backdrop",
          "The person responsible for painting the backdrop must not judge the scenery competition.",
          "The person responsible for painting the backdrop", ban, "judging the scenery competition",
          "the person responsible for painting the backdrop",
          ("Rena", "The festival is in April. Rena is responsible for painting the backdrop.", (1, 3)),
          ("Joran", "Rena is responsible for painting the backdrop. Joran is Rena's assistant.", (1,)),
          ("Rena", "Rena supplied paint for the backdrop. Responsibility for painting it is unrecorded.", (1,)), gap="missing")
    group("name_and_office", "grain",
          "The grain exchange president may extend the bidding period.",
          "The grain exchange president", yes, "extending the bidding period",
          "the grain exchange president",
          ("Amari", "The grain exchange president is known as the presiding broker. Amari is the presiding broker.", (1, 2, 3)),
          ("Nell", "The grain exchange president is known as the presiding broker. Nell is the presiding broker's deputy.", (1,)),
          ("Amari", "Amari resigned as grain exchange president and holds no office now.", (1,)))
    group("name_and_office", "shelter",
          "The coordinator appointed to manage the animal shelter must count the kennels.",
          "The coordinator appointed to manage the animal shelter", duty, "counting the kennels",
          "the coordinator appointed to manage the animal shelter",
          ("Devika", "The mayor appointed Devika as coordinator to manage the animal shelter.", (1, 2)),
          ("the mayor", "The mayor appointed Devika as coordinator to manage the animal shelter.", (1,)),
          ("Devika", "Devika was nominated to manage the shelter. The appointment has not yet been made.", (1,)))
    group("name_and_office", "compass",
          "The navigation instructor shall not select the compass supplier.",
          "The navigation instructor", ban, "selecting the compass supplier",
          "the navigation instructor",
          ("the sailing tutor", "The sailing tutor and the navigation instructor are one and the same person.", (1, 2)),
          ("the sailing tutor's business partner", "The sailing tutor and the navigation instructor are one and the same person.", (1,)),
          ("the sailing tutor", "The sailing tutor attended a seminar on navigation.", (1,)), gap="missing")

    group("qualification_proof", "mill",
          "A miller may request a second weighing if the miller filed a written objection.",
          "A miller", yes, "requesting a second weighing",
          ("the miller", "The miller filed a written objection.", (1, 2)),
          ("the miller", "An objection in writing was filed by the miller.", (1, 2)),
          ("the miller's accountant", "The miller filed a written objection.", (1,)),
          ("the miller", "The miller's only objection was oral.", (1,)))
    group("qualification_proof", "argosy",
          "A shipowner with a current berth reservation may enter the waiting basin.",
          "A shipowner with a current berth reservation", yes, "entering the waiting basin",
          "a shipowner with a current berth reservation",
          "a vessel owner whose berth booking remains valid",
          "the captain hired by a shipowner with a valid berth booking",
          "a shipowner whose berth reservation status is not recorded", gap="missing")
    group("qualification_proof", "bakery",
          "Each baker who has received both the flour and the yeast shall start a batch.",
          "Each baker who has received both the flour and the yeast", duty, "starting a batch",
          ("the baker", "The baker received the flour. The baker received the yeast.", (1, 2, 3)),
          ("the baker", "The yeast was delivered to the baker. The oven is cold. The flour reached the same baker.", (1, 2, 4)),
          ("the delivery driver", "The delivery driver brought the baker both the flour and the yeast.", (1,)),
          ("the baker", "The baker received the flour. The yeast was delivered to another baker.", (1,)), gap="missing")
    group("qualification_proof", "vouchers",
          "A booth attendant other than the shift leader must not redeem a green voucher.",
          "A booth attendant other than the shift leader", ban, "redeeming a green voucher",
          "a booth attendant other than the shift leader",
          "an attendant at the booth who does not lead the shift",
          "the voucher printer who supplied a booth attendant other than the shift leader",
          "the booth attendant who leads the shift")

    assert len(rows) == len({(r["passage"], r["question"]) for r in rows}) == 64
    assert len({r["id"] for r in rows}) == 16
    assert set(Counter(r["category"] for r in rows).values()) == {16}
    assert Counter(r["label"] for r in rows) == {yes: 12, duty: 10, ban: 10, "unknown": 32}
    return rows


def fingerprint(rows):
    return sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
