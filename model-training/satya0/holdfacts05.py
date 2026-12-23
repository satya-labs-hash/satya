"""Held-out, hand-written reading contrasts for Satya 0.5.

Only the stated policy and facts govern each independent question. The label
describes the action actually asked about. Silence, a missing prerequisite,
and a carve-out without a replacement rule do not establish a new direction.
Source positions include facts needed to apply a rule, in passage order.
"""

from route04 import MARK


def cases(root):
    """Return independent inputs grouped by the contrast under examination."""
    del root  # This test uses no external text, training prompts or model output.
    rows = []
    allow, duty, ban, missing = "permitted", "required", "prohibited", "unknown"

    def group(category, name, policy, question, variants):
        assert len(variants) == 4
        for facts, alternate, label, positions in variants:
            passage = " ".join(part for part in (policy, facts) if part)
            query = alternate or question
            assert query.endswith("?")
            split = MARK.split(passage)
            assert all(piece.endswith(".") for piece in split)
            assert list(positions) == sorted(set(positions))
            assert all(1 <= offset <= len(split) for offset in positions)
            assert (label == missing) == (not positions)
            rows.append(dict(id="facts05-" + name, category=category,
                             passage=passage, question=query, label=label,
                             sources=list(positions)))

    # An exception removes the stated rule. It need not supply an alternative.
    group("exception", "garden",
          "Visitors must not enter the garden unless the gatekeeper has issued them a pass.",
          "How does the rule treat this visitor entering the garden?", [
              ("The gatekeeper did not issue this visitor a pass.", "", ban, (1, 2)),
              ("The gatekeeper issued this visitor a pass.", "", missing, ()),
              ("", "", missing, ()),
              ("The gatekeeper issued another visitor a pass.", "", missing, ()),
          ])
    group("exception", "invoice",
          "Every invoice must be printed, except an invoice marked digital.",
          "What does the policy say about printing this invoice?", [
              ("The invoice is marked digital.", "", missing, ()),
              ("The invoice is not marked digital.", "", duty, (1, 2)),
              ("The invoice is marked digital. Printing digital invoices is forbidden.", "", ban, (2, 3)),
              ("The invoice is marked digital. The clerk may print digital invoices at will.",
               "How is the clerk printing this invoice classified?", allow, (2, 3)),
          ])
    group("exception", "delivery",
          "Couriers may use the freight lift except during an inspection.",
          "What is the status of a courier using the freight lift now?", [
              ("An inspection is in progress.", "", missing, ()),
              ("No inspection is in progress.", "", allow, (1, 2)),
              ("An inspection is scheduled for next week.", "", missing, ()),
              ("An inspection is in progress. During inspections couriers shall not use the freight lift.",
               "", ban, (2, 3)),
          ])
    group("exception", "waiver",
          "All teams other than those with a waiver shall attend the briefing. "
          "Teams with a waiver are free to attend the briefing at their discretion.",
          "What does the policy say about the blue team attending the briefing?", [
              ("The blue team has a waiver.", "", allow, (2, 3)),
              ("The blue team holds no waiver.", "", duty, (1, 3)),
              ("The blue team applied for a waiver.", "", missing, ()),
              ("The red team has a waiver.", "", missing, ()),
          ])

    # Establish the premise, deny it, omit it, or make it about another subject.
    group("condition", "beacon",
          "If the beacon is red, the crew must close the channel.",
          "How is the crew closing the channel treated?", [
              ("The beacon is red.", "", duty, (1, 2)),
              ("The beacon is not red.", "", missing, ()),
              ("", "", missing, ()),
              ("The beacon is red.", "How is the crew opening the channel treated?", missing, ()),
          ])
    group("condition", "ticket",
          "A passenger may board the launch if the passenger holds a ticket and wears a life jacket.",
          "What is the status of this passenger boarding the launch?", [
              ("This passenger holds a ticket. This passenger wears a life jacket.", "", allow, (1, 2, 3)),
              ("This passenger holds a ticket.", "", missing, ()),
              ("This passenger wears a life jacket. Another passenger holds a ticket.", "", missing, ()),
              ("This passenger wears a life jacket. This passenger holds a ticket.", "", allow, (1, 2, 3)),
          ])
    group("condition", "track",
          "When fog is present, runners are prohibited from using the outer track. "
          "When fog is absent, runners may use the outer track.",
          "What does the policy say about runners using the outer track?", [
              ("Fog is absent.", "", allow, (2, 3)),
              ("Fog is present.", "", ban, (1, 3)),
              ("The wind is strong.", "", missing, ()),
              ("Fog is present.", "What does the policy say about runners using the inner track?", missing, ()),
          ])
    group("condition", "lock",
          "If either lock is broken, the keeper is required to seal the entrance.",
          "How does the instruction treat the keeper sealing the entrance?", [
              ("The left lock is broken.", "", duty, (1, 2)),
              ("Neither lock is broken.", "", missing, ()),
              ("The left lock is intact. The right lock is broken.", "", duty, (1, 3)),
              ("The left lock is intact.", "", missing, ()),
          ])

    # Select a norm by facts identifying the subject of the question.
    group("actor_identity", "roster",
          "The supervisor may approve a refund. A trainee must not approve a refund.",
          "What is the status of Dara approving a refund?", [
              ("Dara is the supervisor.", "", allow, (1, 3)),
              ("Dara is a trainee.", "", ban, (2, 3)),
              ("Dara met the supervisor.", "", missing, ()),
              ("Dara is a trainee. Jo is the supervisor.",
               "What is the status of Jo approving a refund?", allow, (1, 4)),
          ])
    group("actor_identity", "desk",
          "The closing clerk must count the envelopes. The opening clerk may count the envelopes.",
          "What does the rule say about Alex counting the envelopes?", [
              ("The opening clerk is Alex.", "", allow, (2, 3)),
              ("The closing clerk is Alex.", "", duty, (1, 3)),
              ("The closing clerk called Alex.", "", missing, ()),
              ("The opening clerk is Alex. Kim is the closing clerk.",
               "How is Kim counting the envelopes treated?", duty, (1, 4)),
          ])
    group("actor_identity", "outpost",
          "North outpost guards are required to report at noon. "
          "South outpost guards are forbidden to report at noon.",
          "What is the status of this guard reporting at noon?", [
              ("This guard belongs to the south outpost.", "", ban, (2, 3)),
              ("This guard belongs to the north outpost.", "", duty, (1, 3)),
              ("This guard visited the north outpost.", "", missing, ()),
              ("This guard belongs to the north outpost.",
               "How is this guard reporting at sunset treated?", missing, ()),
          ])
    group("actor_identity", "equipment",
          "A leased projector must be returned on Friday. An owned projector may be returned on Friday.",
          "How is returning the studio projector on Friday classified?", [
              ("The studio projector is leased.", "", duty, (1, 3)),
              ("The studio projector is owned.", "", allow, (2, 3)),
              ("The studio rented a screen.", "", missing, ()),
              ("The studio projector is leased. The hall projector is owned.",
               "How is returning the hall projector on Friday classified?", allow, (2, 4)),
          ])

    # A negative word does not necessarily negate the queried conduct.
    group("negation_scope", "minutes", "",
          "What is the status of the secretary publishing the minutes?", [
              ("The secretary shall not publish the minutes.", "", ban, (1,)),
              ("The secretary is not obliged to publish the minutes.", "", missing, ()),
              ("The secretary may, but need not, publish the minutes.", "", allow, (1,)),
              ("The secretary shall publish the minutes without naming individual voters.",
               "How is the secretary publishing the minutes without naming individual voters treated?",
               duty, (1,)),
          ])
    group("negation_scope", "roofs", "",
          "How is a technician entering the roof area treated?", [
              ("No technician may enter the roof area.", "", ban, (1,)),
              ("No technician is required to enter the roof area.", "", missing, ()),
              ("A technician may enter the roof area without a guide.",
               "What is the status of a technician entering the roof area without a guide?", allow, (1,)),
              ("A technician may not enter the roof area.", "", ban, (1,)),
          ])
    group("negation_scope", "photo",
          "Guides may photograph the courtyard but must not photograph the gallery. "
          "Guides must not sell photographs of the courtyard.",
          "What does the policy say about guides photographing the courtyard?", [
              ("", "", allow, (1,)),
              ("", "What does the policy say about guides photographing the gallery?", ban, (1,)),
              ("", "What does the policy say about guides selling photographs of the courtyard?", ban, (2,)),
              ("", "What does the policy say about guides buying photographs of the courtyard?", missing, ()),
          ])
    group("negation_scope", "records",
          "The custodian shall retain the index and shall not retain the drafts.",
          "What does this provision say about the custodian retaining the index?", [
              ("", "", duty, (1,)),
              ("", "What does this provision say about the custodian retaining the drafts?", ban, (1,)),
              ("", "What does this provision say about the custodian retaining the ledger?", missing, ()),
              ("", "What does this provision say about the auditor retaining the drafts?", missing, ()),
          ])

    # Keep the action constant while changing the source of legal force.
    group("permission_duty", "reports", "",
          "How is the inspector submitting a report treated?", [
              ("The inspector is authorized to submit a report.", "", allow, (1,)),
              ("The inspector is under a duty to submit a report.", "", duty, (1,)),
              ("The inspector is barred from submitting a report.", "", ban, (1,)),
              ("The inspector was asked whether a report had been submitted.", "", missing, ()),
          ])
    group("permission_duty", "mural", "",
          "What does the policy say about a member signing the mural?", [
              ("Signing the mural is compulsory for every member.", "", duty, (1,)),
              ("Signing the mural is optional for every member.", "", allow, (1,)),
              ("Signing the mural is forbidden for every member.", "", ban, (1,)),
              ("Signing the register is compulsory for every member.", "", missing, ()),
          ])
    group("permission_duty", "sample", "",
          "How does the text treat the curator keeping a sample?", [
              ("The curator shall keep a sample.", "", duty, (1,)),
              ("The curator may keep a sample.", "", allow, (1,)),
              ("The curator shall not keep a sample.", "", ban, (1,)),
              ("The curator usually keeps a sample.", "", missing, ()),
          ])
    group("permission_duty", "exhibit",
          "A sponsor may nominate an exhibit. A sponsor must identify the owner of a nominated exhibit. "
          "A sponsor must not sell a nominated exhibit.",
          "What is the status of a sponsor nominating an exhibit?", [
              ("", "", allow, (1,)),
              ("", "What is the status of a sponsor identifying the owner of a nominated exhibit?", duty, (2,)),
              ("", "What is the status of a sponsor selling a nominated exhibit?", ban, (3,)),
              ("", "What is the status of a sponsor buying a nominated exhibit?", missing, ()),
          ])

    # Additional facts may matter or merely repeat a word in the instruction.
    group("fact_relevance", "clock",
          "The editor must release the schedule when the clock strikes six.",
          "What is the status of the editor releasing the schedule now?", [
              ("The clock now strikes six. The office has no windows.", "", duty, (1, 2)),
              ("The office has no windows. The clock now strikes six.", "", duty, (1, 3)),
              ("The office has six windows.", "", missing, ()),
              ("The clock will strike six in an hour.", "", missing, ()),
          ])
    group("fact_relevance", "seal",
          "When a crate has a broken seal, porters may open that crate. "
          "When a crate has an intact seal, porters may not open that crate.",
          "What does the provision say about porters opening the green crate?", [
              ("The green crate has an intact seal. The blue crate has a broken seal.", "", ban, (2, 3)),
              ("The blue crate has an intact seal. The green crate has a broken seal.", "", allow, (1, 4)),
              ("The blue crate has a broken seal. The green crate is nearby.", "", missing, ()),
              ("The green crate has an intact seal. The blue crate has a broken seal.",
               "How is a porter opening the blue crate treated?", allow, (1, 4)),
          ])
    group("fact_relevance", "permit",
          "Holders of a current pass may reserve a court. Holders of an expired pass must not reserve a court.",
          "How is Mika reserving a court treated?", [
              ("Mika holds a current pass. The court has a new net.", "", allow, (1, 3)),
              ("The court has a new net. Mika holds an expired pass.", "", ban, (2, 4)),
              ("Mika holds a pass. The net warranty has expired.", "", missing, ()),
              ("Mika holds a current pass. The court has a new net.",
               "How is Mika reserving a locker treated?", missing, ()),
          ])
    group("fact_relevance", "storage",
          "All sealed boxes must go into storage. All unsealed boxes are prohibited from going into storage.",
          "What is the status of the red box going into storage?", [
              ("The red box is sealed. The blue box is unsealed.", "", duty, (1, 3)),
              ("The red box is unsealed. The blue box is sealed.", "", ban, (2, 3)),
              ("The blue box is sealed. The red box is heavy.", "", missing, ()),
              ("The red box is sealed. The blue box is unsealed.",
               "How is the blue box going into storage treated?", ban, (2, 4)),
          ])

    assert len(rows) == len({(r["passage"], r["question"]) for r in rows}) == 96
    assert len({r["id"] for r in rows}) == 24
    return rows
