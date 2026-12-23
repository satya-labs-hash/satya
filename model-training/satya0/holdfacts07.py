"""Frozen fictional identity and qualification contrasts, independent of the readers.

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
            rows.append(dict(id="fiction07-" + tag, category=category, kind=order[i],
                             passage=passage, question=question, holder=holder,
                             label=label if i < 2 else "unknown",
                             sources=list(sources) if i < 2 else []))

    group("nested_office", "quay",
          "The chair of the committee that sets quay fees may call an emergency meeting.",
          "The chair of the committee that sets quay fees", yes, "calling an emergency meeting",
          "the chair of the committee that sets quay fees",
          "the person who chairs the quay fee setting committee",
          "the secretary to the chair of the committee that sets quay fees",
          "the chair of a committee whose responsibilities are unspecified", gap="missing")
    group("nested_office", "loomhouse",
          "The supervisor of the crew that repaired the loom shall submit the repair log.",
          "The supervisor of the crew that repaired the loom", duty, "submitting the repair log",
          "the supervisor of the crew that repaired the loom",
          "the loom repair crew's supervisor",
          "a crew member who reported to the supervisor during the loom repair",
          "the supervisor of the crew that inspected the loom but did not repair it")
    group("nested_office", "founders",
          "The treasurer of the association that runs the founders' fair must not bid for a stall.",
          "The treasurer of the association that runs the founders' fair", ban, "bidding for a stall",
          "the treasurer of the association that runs the founders' fair",
          "the founders' fair organizing association's treasurer",
          "the assistant to the treasurer of the association running the founders' fair",
          "the treasurer of an association whose connection to the fair is unknown", gap="missing")

    group("current_capacity", "trails",
          "A trail guide with a valid winter endorsement may lead a snowshoe tour.",
          "A trail guide with a valid winter endorsement", yes, "leading a snowshoe tour",
          "a trail guide with a valid winter endorsement",
          "a trail guide whose winter endorsement is still in force",
          "the dispatcher of a trail guide with a valid winter endorsement",
          "a trail guide whose only winter endorsement has expired")
    group("current_capacity", "lockhouse",
          "The lock keeper on duty at midnight must record the water level.",
          "The lock keeper on duty at midnight", duty, "recording the water level",
          "the lock keeper on duty at midnight",
          "the lock keeper whose shift includes midnight",
          "the boat captain who spoke to the lock keeper at midnight",
          "a lock keeper whose shift times are not stated", gap="missing")
    group("current_capacity", "clock",
          "A clock restorer serving a suspension shall not authenticate a dial.",
          "A clock restorer serving a suspension", ban, "authenticating a dial",
          "a clock restorer serving a suspension",
          "a clock restorer who is currently suspended",
          "the employer of a clock restorer serving a suspension",
          "a clock restorer whose suspension ended last week")

    group("designation", "procession",
          "The marshal of the lantern procession may change the route.",
          "The marshal of the lantern procession", yes, "changing the route",
          "the marshal of the lantern procession",
          ("Tamsin", "The council appointed Tamsin as marshal of the lantern procession.", (1, 2)),
          ("Lio", "The council appointed Tamsin as marshal of the lantern procession. Lio chairs the council.", (1,)),
          ("Tamsin", "The council interviewed Tamsin for the post of marshal of the lantern procession.", (1,)),
          gap="missing")
    group("designation", "maps",
          "The custodian of the relief maps shall inventory the drawers.",
          "The custodian of the relief maps", duty, "inventorying the drawers",
          "the custodian of the relief maps",
          ("the keeper of the charts", "The keeper of the charts and the custodian of the relief maps are the same person.", (1, 2)),
          ("the keeper's apprentice", "The keeper of the charts and the custodian of the relief maps are the same person.", (1,)),
          ("the keeper of the charts", "The keeper of the charts shares an office with the custodian of the relief maps.", (1,)),
          gap="missing")
    group("designation", "ceramics",
          "The ceramics jury foreperson must not exhibit a vase.",
          "The ceramics jury foreperson", ban, "exhibiting a vase",
          "the ceramics jury foreperson",
          ("Ivo", "The exhibition opens in March. Ivo serves as the ceramics jury foreperson.", (1, 3)),
          ("Elva", "Ivo serves as the ceramics jury foreperson. Elva advises Ivo on procedure.", (1,)),
          ("Ivo", "Ivo no longer serves as the ceramics jury foreperson.", (1,)))

    group("passive_actor", "observatory",
          "A key to the telescope room may be issued by the night director of the observatory to a visiting scholar.",
          "the night director of the observatory", yes, "issuing a key to the telescope room to a visiting scholar",
          "the night director of the observatory",
          "the observatory's night director",
          "a visiting scholar who received a key from the night director",
          "a director of the observatory whose shift is unspecified", gap="missing")
    group("passive_actor", "cobblestones",
          "The paving samples shall be delivered to the survey office by the contractor selected for the square.",
          "the contractor selected for the square", duty, "delivering the paving samples to the survey office",
          "the contractor selected for the square",
          "the contractor chosen to work on the square",
          "the survey office clerk receiving the samples",
          "a contractor who bid for the square and was not selected")
    group("passive_actor", "envelopes",
          "The sealed envelope must not be opened by a courier assigned to transport it.",
          "a courier assigned to transport it", ban, "opening the sealed envelope",
          "a courier assigned to transport the sealed envelope",
          "the courier tasked with carrying that envelope",
          "the coordinator who assigned the courier to transport the envelope",
          "a courier whose delivery assignments are not known", gap="missing")

    group("consultation", "tides",
          "After consulting the tide observer, the harbor engineer may revise the docking schedule.",
          "the harbor engineer", yes, "revising the docking schedule",
          ("the harbor engineer", "The harbor engineer consulted the tide observer.", (1, 2)),
          ("the engineer for the harbor", "Consultation between the harbor engineer and the tide observer has taken place.", (1, 2)),
          ("the tide observer", "The harbor engineer consulted the tide observer.", (1,)),
          ("the harbor engineer", "A meeting with the tide observer is on the calendar.", (1,)), gap="missing")
    group("consultation", "gardens",
          "Upon receipt of the botanist's written advice, the director of the garden shall update the planting list.",
          "the director of the garden", duty, "updating the planting list",
          ("the director of the garden", "The director received the botanist's written advice.", (1, 2)),
          ("the garden director", "The botanist's written advice has reached the garden director.", (1, 2)),
          ("the botanist", "The director received the botanist's written advice.", (1,)),
          ("the director of the garden", "The director has received only oral advice from the botanist.", (1,)))
    group("consultation", "referee",
          "A tournament referee who consulted a team coach about the match must not score the match.",
          "A tournament referee who consulted a team coach about the match", ban, "scoring the match",
          "a tournament referee who consulted a team coach about the match",
          "a tournament referee who sought advice on the match from a team coach",
          "the team coach consulted by the tournament referee about the match",
          "a tournament referee who did not consult any team coach about the match")

    group("express_exception", "nursery",
          "All nursery workers except trainees may sign a seedling certificate.",
          "All nursery workers except trainees", yes, "signing a seedling certificate",
          "a nursery worker who is not a trainee",
          "a worker at the nursery who has completed training and is no longer a trainee",
          "the sibling of a nursery worker who is not a trainee",
          "a nursery worker still classified as a trainee")
    group("express_exception", "costumes",
          "Each costume maker other than the lead designer must label the fabric rolls.",
          "Each costume maker other than the lead designer", duty, "labeling the fabric rolls",
          "a costume maker other than the lead designer",
          "a person who makes costumes and is not the lead designer",
          "a fabric supplier to a costume maker who is not the lead designer",
          "a costume maker who is also the lead designer")
    group("express_exception", "relay",
          "A relay official, except one appointed by the athletes, shall not train a runner.",
          "A relay official, except one appointed by the athletes", ban, "training a runner",
          "a relay official not appointed by the athletes",
          "an official of the relay whom the athletes did not appoint",
          "a runner who advised a relay official not appointed by the athletes",
          "a relay official appointed by the athletes")

    group("personal_condition", "ribbons",
          "A ribbon weaver may enter the contest if she holds a guild permit.",
          "A ribbon weaver", yes, "entering the contest",
          ("the ribbon weaver", "The ribbon weaver holds a guild permit.", (1, 2)),
          ("the woman who weaves ribbons", "The ribbon weaver possesses a guild permit.", (1, 2)),
          ("the permit clerk", "The ribbon weaver holds a guild permit. The permit clerk issued it.", (1,)),
          ("the ribbon weaver", "The ribbon weaver's sister holds a guild permit.", (1,)), gap="missing")
    group("personal_condition", "ferries",
          "A ferry company must publish its timetable if it operates a night crossing.",
          "A ferry company", duty, "publishing its timetable",
          ("the ferry company", "The ferry company operates a night crossing.", (1, 2)),
          ("the company running the ferries", "The ferry company runs a crossing at night.", (1, 2)),
          ("the ferry company's parent corporation", "The ferry company operates a night crossing.", (1,)),
          ("the ferry company", "Another ferry company operates a night crossing. This ferry company operates only in daylight.", (1,)))
    group("personal_condition", "stamps",
          "A stamp dealer must not appraise a collection if he owns a share of it.",
          "A stamp dealer", ban, "appraising the collection",
          ("the stamp dealer", "The stamp dealer owns a share of the collection.", (1, 2)),
          ("the dealer in stamps", "The stamp dealer is a part owner of the collection.", (1, 2)),
          ("the stamp dealer's accountant", "The stamp dealer owns a share of the collection.", (1,)),
          ("the stamp dealer", "The stamp dealer owns a share of a different collection.", (1,)), gap="missing")

    group("two_conditions", "paddles",
          "A paddler may cross the inlet if the paddler has a beacon and a chart.",
          "A paddler", yes, "crossing the inlet",
          ("the paddler", "The paddler has a beacon. The paddler has a chart.", (1, 2, 3)),
          ("the person paddling", "The paddler carries a chart. The guide is ashore. The paddler carries a beacon.", (1, 2, 4)),
          ("the paddler's guide", "The paddler has a beacon. The paddler has a chart.", (1,)),
          ("the paddler", "The paddler has a beacon. The guide has a chart.", (1,)), gap="missing")
    group("two_conditions", "seeds",
          "A seed exporter must post a bond if the exporter is registered and its license is active.",
          "A seed exporter", duty, "posting a bond",
          ("the seed exporter", "The seed exporter is registered. Its license is active.", (1, 2, 3)),
          ("the firm exporting seeds", "The seed export firm holds an active license. The firm is on the register.", (1, 2, 3)),
          ("the licensing officer", "The seed exporter is registered. Its license is active.", (1,)),
          ("the seed exporter", "The seed exporter is registered. Its license has expired.", (1,)))
    group("two_conditions", "judging",
          "A judge must not grade an entry if the judge advised its author and reviewed its draft.",
          "A judge", ban, "grading the entry",
          ("the judge", "The judge advised the author of the entry. The judge reviewed its draft.", (1, 2, 3)),
          ("the judge", "The entry's draft was reviewed by the judge. The author of the entry received advice from the judge.", (1, 2, 3)),
          ("the author of the entry", "The judge advised the author of the entry. The judge reviewed its draft.", (1,)),
          ("the judge", "The judge advised the author of the entry. A different judge reviewed its draft.", (1,)), gap="missing")

    group("institution", "parade",
          "The registrar of the East Ward may approve a parade permit.",
          "The registrar of the East Ward", yes, "approving a parade permit",
          "the registrar of the East Ward",
          "the East Ward registrar",
          "the East Ward registrar's assistant",
          "the registrar of a ward whose name is not given", gap="missing")
    group("institution", "bursary",
          "The bursar of the college that awarded the scholarship shall notify the recipient.",
          "The bursar of the college that awarded the scholarship", duty, "notifying the recipient",
          "the bursar of the college that awarded the scholarship",
          "the scholarship awarding college's bursar",
          "the recipient's adviser at the college that awarded the scholarship",
          "the bursar of a college that did not award the scholarship")
    group("institution", "museum",
          "A trustee of the museum that requested the loan may not value the painting.",
          "A trustee of the museum that requested the loan", ban, "valuing the painting",
          "a trustee of the museum that requested the loan",
          "a trustee of the museum seeking that loan",
          "the curator reporting to a trustee of the museum that requested the loan",
          "a museum trustee whose museum's role in the loan is unspecified", gap="missing")

    group("qualification_by_conduct", "printer",
          "A printer who declined the subsidy may appeal the fee.",
          "A printer who declined the subsidy", yes, "appealing the fee",
          "a printer who declined the subsidy",
          "a printer who turned down the subsidy",
          "the subsidy officer who processed the printer's refusal",
          "a printer who accepted the subsidy")
    group("qualification_by_conduct", "residency",
          "An artist who requested a residency extension must provide a portfolio.",
          "An artist who requested a residency extension", duty, "providing a portfolio",
          "an artist who requested a residency extension",
          "an artist who asked for a longer residency",
          "the manager who received the artist's request for a residency extension",
          "an artist whose plans for a residency extension are not stated", gap="missing")
    group("qualification_by_conduct", "arbitrator",
          "An arbitrator who advised either party before the hearing shall not sign the award.",
          "An arbitrator who advised either party before the hearing", ban, "signing the award",
          "an arbitrator who advised a party before the hearing",
          "an arbitrator who gave one of the parties advice prior to the hearing",
          "the party who received advice from an arbitrator before the hearing",
          "an arbitrator who advised neither party before the hearing")

    assert len(rows) == len({(r["passage"], r["question"]) for r in rows}) == 120
    assert len({r["id"] for r in rows}) == 30
    assert set(Counter(r["category"] for r in rows).values()) == {12}
    assert Counter(r["label"] for r in rows) == {yes: 20, duty: 20, ban: 20, "unknown": 60}
    return rows


def fingerprint(rows):
    return sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
