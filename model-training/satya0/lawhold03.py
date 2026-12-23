"""Independent closed-passage questions using the USLM statutory test split.

Each pair asks about one express rule and one matter not settled by that
sentence. Missing support never implies that the conduct is forbidden.
Facts in the question apply to both sides. The answers concern only the
supplied sentence and are not an opinion on the law outside that sentence.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random


# Section, unique sentence opening, stipulated context, question with one slot,
# explicit slot, unsupported slot. A record changes only an actor or an act.
_ITEMS = {
    ("permitted", "actor"): (
        ("t28/s1444", "Any action brought under section 2410",
         "The action against the United States is pending in a State court under section 2410.",
         "How does this sentence treat removal by {} to the United States district court "
         "for the district and division where the action is pending?",
         "the United States", "a private co-defendant"),
        ("t15/s719c", "The Commission may request such information and assistance",
         "The Commission considers the information necessary for its statutory responsibilities.",
         "What does the passage establish about {} asking a Federal agency for that information?",
         "the Commission", "a state legislature"),
        ("t15/s6405", "The Council may establish an alternative means",
         "A different collection method is found to be more efficient and effective.",
         "How is the adoption of that method by {} treated here?",
         "the Council", "a private distributor"),
        ("t15/s7243", "The Commission may exempt any person",
         "The Commission considers an exemption necessary and appropriate.",
         "What status does this sentence give to {} exempting someone from subsection (a)?",
         "the Commission", "an issuer's compensation committee"),
        ("t28/s1446", "If defendants are served at different times",
         "Service is staggered. A later-served defendant files a notice of removal. "
         "The earlier-served defendant has not previously initiated or agreed to removal.",
         "What does this sentence establish about {} now consenting to removal?",
         "the earlier-served defendant", "the plaintiff"),
        ("t28/s1738C", "The Attorney General may bring a civil action",
         "A violation of subsection (a) has occurred.",
         "How does the text treat {} bringing a civil action against the violator in the "
         "appropriate United States district court for declaratory and injunctive relief?",
         "the Attorney General", "a county attorney"),
    ),
    ("permitted", "action"): (
        ("t11/s106", "The court may hear and determine any issue",
         "The issue concerns application of the referenced sections to a governmental unit.",
         "How does the quoted text classify the court's decision to {}?",
         "hear and decide that issue", "publish the governmental unit's accounting records"),
        ("t15/s4912", "The Secretary shall provide reasonable public services",
         "The amount is reasonable and consistent with section 552 of title 5.",
         "How does this provision treat the Secretary's decision to {}?",
         "charge that fee for access to Data Bank information",
         "refund a fee previously collected for Data Bank access"),
        ("t15/s6411", "Upon petition by affected parties",
         "Affected parties have filed a petition.",
         "What does the sentence establish about the Secretary of Commerce choosing to {}?",
         "prepare and submit the report at annual intervals",
         "commission an external audit of the report"),
        ("t28/s474", "The chief judge of a circuit may designate",
         "The other judge sits on the same district court.",
         "How does this sentence classify a district court's chief judge deciding to {}?",
         "designate that judge to perform the chief judge's paragraph (1) responsibilities",
         "award that judge extra pay for performing the paragraph (1) responsibilities"),
        ("t28/s1452", "The court to which such claim or cause of action is removed",
         "The claim was removed to this court and an equitable ground exists.",
         "How does the passage treat this court's decision to {}?",
         "remand the claim on that ground", "assess a filing surcharge for the claim"),
        ("t35/s292", "A person who has suffered a competitive injury",
         "A violation of this section caused the claimant a competitive injury.",
         "What does this text establish about the claimant filing a civil action in a "
         "United States district court to seek {}?",
         "damages adequate to compensate for the injury", "an injunction against future violations"),
    ),
    ("prohibited", "actor"): (
        ("t11/s112", "The court, the United States trustee, the trustee, and such auditor",
         "The child's name is kept in the specified nonpublic record.",
         "What status does the passage give to disclosure of that name by {}?",
         "the United States trustee", "the child's school principal"),
        ("t15/s4504", "Notwithstanding any other provision of law, the Secretary shall not initiate",
         "It is 1988. The alleged civil violation falls under subsection (a)(1).",
         "What is the status of {} initiating a new audit for the purpose of starting a civil enforcement action?",
         "the Secretary", "a state inspector general"),
        ("t15/s7211", "Each member of the Board shall serve on a full-time basis",
         "The outside job would be concurrent with service at the Board.",
         "How does the sentence treat {} taking a second job with another employer?",
         "a Board member", "a clerical employee who is not a Board member"),
        ("t15/s8201", "No State other than the home State of an insured",
         "The policy is nonadmitted insurance.",
         "What does this text establish about {} requiring a premium tax payment for that policy?",
         "a State other than the insured's home State", "the federal government"),
        ("t28/s478", "Subject to subsection (d), in no event shall any member",
         "Subsection (d) supplies no exception here.",
         "How is service for five years by {} treated in this sentence?",
         "a member of the advisory group", "a consultant to the group who is not a member"),
        ("t28/s1738A", "A court of a State may not modify a visitation determination",
         "The original State court retains jurisdiction and has not declined to exercise it.",
         "How does this sentence treat {} modifying that court's visitation determination?",
         "a court of a different State", "a private mediator"),
    ),
    ("prohibited", "action"): (
        ("t15/s2904", "A Board member who is a representative of an agency",
         "The prior Chair represented the same agency as the current Board member.",
         "How does this rule treat the current agency representative's decision to {}?",
         "serve as Chair this term", "attend a Board meeting this term"),
        ("t15/s6407", "No funds collected by the Council shall be used",
         "The funds were collected by the Council. No statutory recommendation is involved.",
         "What does this passage establish about using these funds to {}?",
         "influence an election", "pay for routine accounting services"),
        ("t15/s7212", "It shall be unlawful for any person that is not a registered",
         "The firm is not a registered public accounting firm.",
         "How does the quoted text treat this firm preparing {} for a broker?",
         "an audit report", "a payroll schedule unrelated to an audit"),
        ("t17/s1204", "No criminal proceeding shall be brought under this section",
         "Six years have elapsed since the cause of action arose. No proceeding has begun.",
         "How does this sentence classify starting {} at that point?",
         "a criminal proceeding under this section", "a civil damages action"),
        ("t28/s1715", "An order giving final approval of a proposed settlement",
         "Both officials have been served as required. The later service occurred 30 days ago.",
         "What does this text establish about the court {} today?",
         "issuing an order of final approval of the proposed settlement",
         "scheduling a hearing about the proposed settlement"),
        ("t35/s299", "For purposes of this subsection, accused infringers",
         "The sole basis is the allegation that each defendant infringed the patent in suit.",
         "What does this sentence establish about the court {} on that basis?",
         "joining the accused infringers as defendants in one action",
         "ordering a separate discovery schedule for each defendant"),
    ),
    ("required", "actor"): (
        ("t15/s719d", "Such comments shall be made available to the public",
         "The specified comments have been submitted to the President and no exemption applies.",
         "How does the passage treat {} making the comments available to the public at submission?",
         "the President", "a congressional committee"),
        ("t15/s3132", "The joint committee shall also consider the comments",
         "State and local officials have submitted comments on the Economic Report.",
         "What does this text establish about {} considering those comments?",
         "the joint committee", "a state budget office"),
        ("t15/s6404", "The qualified industry organizations shall select",
         "",
         "How does this sentence classify the selection of the Council's retail marketer, "
         "public and producer members by {}?",
         "the qualified industry organizations", "the Secretary of Energy"),
        ("t28/s472", "In developing its recommendations, the advisory group of a district court shall promptly",
         "Recommendations are being developed.",
         "What is the status of {} promptly completing a thorough assessment of the court's civil and criminal dockets?",
         "the district court's advisory group", "the local bar association"),
        ("t28/s481", "Each United States district court shall record",
         "The information has been prescribed pursuant to subsection (b).",
         "How does the text treat {} recording that information?",
         "a United States district court", "a state trial court"),
        ("t35/s290", "Within one month after the decision is rendered",
         "The decision has been rendered.",
         "How does the sentence treat {} giving the Director notice of the decision within one month?",
         "the clerk of the court", "the prevailing party"),
    ),
    ("required", "action"): (
        ("t15/s719e", "The President shall promptly notify the House",
         "The referenced delay has been authorized.",
         "What does this sentence establish about the President's obligation or discretion to {}?",
         "promptly notify both houses of Congress of the authorization",
         "hold a public hearing on the authorization"),
        ("t15/s4502", "The Secretary shall assure that the amount remaining in escrow",
         "The money remaining in escrow is for direct restitution of refined petroleum product claims.",
         "How is the Secretary's decision to {} treated by this sentence?",
         "ensure equitable allocation of the money among claimants",
         "invite public comment on the allocation of the money"),
        ("t15/s7244", "The Commission shall, in consultation with the Secretary of Labor",
         "",
         "How does the passage classify the Commission's decision to {}?",
         "issue clarifying rules to prevent evasion in consultation with the Secretary of Labor",
         "send a quarterly report on rule enforcement to the Secretary of Labor"),
        ("t28/s479", "The Judicial Conference shall transmit copies",
         "",
         "What status does the sentence give to the Judicial Conference {}?",
         "sending report copies to the United States district courts",
         "publishing the report on its website"),
        ("t28/s1447", "A certified copy of the order of remand shall be mailed",
         "An order of remand has been issued.",
         "How does this sentence treat the clerk {}?",
         "mailing a certified copy of the order to the State court clerk",
         "retaining a duplicate of the order for five years"),
        ("t35/s297", "The Commissioner of Patents shall notify the invention promoter",
         "A complaint is to be made publicly available.",
         "How does the text classify the Commissioner of Patents {} before publication?",
         "giving the invention promoter reasonable time to reply",
         "checking the invention promoter's financial condition"),
    ),
}


def cases(test_path):
    """Read each quote from the archived section, with zero-based [start,end) offsets."""
    with Path(test_path).open(encoding="utf-8") as handle:
        source = {r["section"]: r["text"] for r in map(json.loads, handle)}
    rng = random.Random(170323)
    result = []
    for (label, category), group in _ITEMS.items():
        flips = [False, True] * (len(group) // 2)
        rng.shuffle(flips)
        for (ref, anchor, context, question, supported, extra), flip in zip(group, flips, strict=True):
            section = "/us/usc/" + ref
            original = source[section]
            if original.count(anchor) != 1:
                raise ValueError("Missing or ambiguous anchor: " + section)
            start = original.index(anchor)
            end = original.index(".", start) + 1
            quote = original[start:end]
            prefix = f'Use only the following sentence. "{quote}" '
            if context:
                prefix += context + " "
            prompts = [prefix + question.format(slot) for slot in (supported, extra)]
            labels = [label, "unknown"]
            if flip:
                prompts.reverse()
                labels.reverse()
            result.append(dict(id="law03-" + ref.replace("/", "-"), category=category,
                               section=section, quote=quote, start=start, end=end,
                               quote_sha256=sha256(quote.encode("utf-8")).hexdigest(),
                               prompt=prompts, label=labels))
    rng.shuffle(result)
    if len({r["section"] for r in result}) != 36 or len({p for r in result for p in r["prompt"]}) != 72:
        raise ValueError("Expected 36 different sections and 72 unique questions")
    for pos in (0, 1):
        if Counter(r["label"][pos] for r in result) != {
                "permitted": 6, "prohibited": 6, "required": 6, "unknown": 18}:
            raise ValueError("Unbalanced answers")
    return result
