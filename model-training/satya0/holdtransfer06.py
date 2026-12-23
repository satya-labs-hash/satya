"""Eleven independent transfer trios, in the order of the 0.5b regression ledger.

Each invented rule stands alone. Facts inside a question are stipulated for
that question only. Evidence indices refer to sentences in the passage.
An exception to a duty or ban does not itself confer permission.
"""
from route04 import MARK


def cases(root):
    del root
    rows = []
    p, b, d, u = "permitted", "prohibited", "required", "unknown"

    def trio(category, rule, variants):
        group = f"transfer06-{len(rows) // 3 + 1:02d}"
        assert len(variants) == 3 and {label == u for _, _, label, _ in variants} == {True, False}
        for extra, question, label, sources in variants:
            passage = " ".join(filter(None, (rule, extra)))
            sentences = MARK.split(passage)
            assert all(s.endswith(".") and s.strip() == s for s in sentences)
            assert question.endswith("?") and question.strip() == question
            assert label in (p, b, d, u) and (label == u) == (not sources)
            assert tuple(sorted(set(sources))) == sources
            assert all(1 <= i <= len(sentences) for i in sources)
            rows.append(dict(id=group, category=category, passage=passage,
                             question=question, label=label, sources=list(sources)))

    # 1. A missing prerequisite is different from a prerequisite known to be absent.
    trio("absent_authorization",
         "Festival lanterns may not be lit or released by a vendor unless the marshal gives written consent.", [
             ("", "The marshal gave no consent. How is a vendor lighting festival lanterns treated?", b, (1,)),
             ("", "The marshal gave only oral consent. What follows about a vendor releasing festival lanterns?", b, (1,)),
             ("", "The vendor requested written consent. What follows about the vendor releasing festival lanterns?", u, ()),
         ])

    # 2. A carve-out plus two disqualifiers, both governed by the same negative.
    trio("compound_carveout",
         "A repair fee may not be charged to a borrower under the tool plan, except for power saws, if the borrower caused no damage or loss.", [
             ("", "A tool plan borrower returned a hand rake and caused neither damage nor loss. How is charging this borrower a repair fee treated?", b, (1,)),
             ("", "A tool plan borrower returned a power saw and caused neither damage nor loss. How is charging this borrower a repair fee treated?", u, ()),
             ("", "Under the tool plan a borrower caused no loss and no damage to a shovel. What follows about charging the borrower a repair fee?", b, (1,)),
         ])

    # 3. An event underway activates a restriction on a particular role.
    trio("event_and_role",
         "If a relay race is held, it shall not include the timekeeper as a runner.", [
             ("", "A relay race is being held. What applies to including the timekeeper as a runner?", b, (1,)),
             ("", "A relay race is being held. What applies to including the timekeeper as a coach?", u, ()),
             ("", "The relay race is underway. What does the rule say about the timekeeper running in that race?", b, (1,)),
         ])

    # 4. A responsibility for determining an issue, not its outcome, triggers the ban.
    trio("delegation_scope",
         "If the reef warden is responsible for deciding whether a diver damaged the reef, the warden must not delegate that decision.", [
             ("", "The reef warden is responsible for deciding whether a diver damaged the reef. How is the warden delegating this decision treated?", b, (1,)),
             ("", "The reef warden must decide whether a diver damaged the reef. How is the warden delegating the task of taking photographs treated?", u, ()),
             ("", "Determining whether a diver damaged the reef is the reef warden's responsibility. What follows about delegating that determination to a ranger?", b, (1,)),
         ])

    # 5. Identify the complete pair, then require positive facts for both members.
    ask = "What does the instruction say about the weaver starting the loom?"
    trio("complete_pair", "The weaver must start the loom if both pedals are locked.", [
        ("The brass pedal is locked. The iron pedal is locked. These are the only two pedals.", ask, d, (1, 2, 3, 4)),
        ("The brass pedal is locked. The iron pedal is loose. These are the only two pedals.", ask, u, ()),
        ("The only pedals are the brass pedal and the iron pedal. The iron pedal is locked. So is the brass pedal.", ask, d, (1, 2, 3, 4)),
    ])

    # 6. A false alternative does not cancel an independently sufficient fact.
    ask = "How does the rule apply to the baker discarding this batch?"
    trio("sufficient_alternative", "The baker must discard a batch if the flour is damp or the yeast is stale.", [
        ("The flour is damp. The yeast is fresh.", ask, d, (1, 2)),
        ("The flour is dry. The yeast is fresh.", ask, u, ()),
        ("The flour is dry. The yeast is stale.", ask, d, (1, 3)),
    ])

    # 7. Explicit exclusion from an exempt subclass.
    ask = "What is the status of this gardener covering the seedlings?"
    trio("exempt_subclass", "Except for trainee gardeners, all gardeners must cover the seedlings.", [
        ("This gardener is not a trainee gardener.", ask, d, (1, 2)),
        ("This gardener is a trainee gardener.", ask, u, ()),
        ("This gardener has never been a trainee gardener and is not one now.", ask, d, (1, 2)),
    ])

    # 8. An independently stated local ban governs the exceptional location.
    ask = "What applies to a visitor wearing gloves here?"
    trio("local_override",
         "Visitors must wear gloves except in the tasting room. In the tasting room visitors must not wear gloves.", [
             ("This is the tasting room.", ask, b, (2, 3)),
             ("This area is outside the tasting room.", ask, d, (1, 3)),
             ("The tasting room is marked on the map.", ask, u, ()),
         ])

    # 9. The attribute must belong to both the target object and the correct part.
    ask = "How does the rule treat a photographer using camera six?"
    trio("part_binding",
         "A photographer may use a camera with a silver dial. A photographer must not use a camera with a red dial.", [
             ("Camera six has a silver strap. Camera three has a red dial.", ask, u, ()),
             ("Camera six has a silver dial. Camera three has a red strap.", ask, p, (1, 3)),
             ("Camera three has a silver strap. Camera six has a red dial.", ask, b, (2, 4)),
         ])

    # 10. Named recipients do not extend to a third party outside either class.
    trio("recipient_scope",
         "A harvest report shall be sent to every vineyard owner and to the Wine Council.", [
             ("", "What applies to sending a harvest report to a journalist who owns no vineyard and is not the Wine Council?", u, ()),
             ("", "What applies to sending a harvest report to a journalist who owns a vineyard?", d, (1,)),
             ("", "How is sending a harvest report to the Wine Council treated?", d, (1,)),
         ])

    # 11. A prohibition on classifying time applies to either direction of a route.
    trio("classification_scope",
         "Time spent by a keeper walking between the lighthouse and the boathouse in either direction shall not count as watch time.", [
             ("", "What applies to counting a keeper's walk from the lighthouse to the boathouse as watch time?", b, (1,)),
             ("", "What applies to counting a keeper's walk from the boathouse to the lighthouse as watch time?", b, (1,)),
             ("", "What applies to counting a keeper's walk from the boathouse to the post office as watch time?", u, ()),
         ])

    assert len(rows) == len({(r["passage"], r["question"]) for r in rows}) == 33
    assert len({r["category"] for r in rows}) == len({r["id"] for r in rows}) == 11
    return rows
