"""Small, manually keyed reading check on held-out 119-149 US Code excerpts.

The question is about the modality of one action in the quoted sentence only.
All premises are stipulated. These labels do not resolve disputes or determine
the applicability of a provision in any jurisdiction.
"""

from collections import Counter
import json
from pathlib import Path


# Each anchor starts a complete sentence and occurs once in the named section.
# The retained USLM test text supplies the quotation, never the training text.
_ITEMS = (
    ("t9/s301", "The Inter-American Convention on International Commercial",
     "How does the passage classify enforcement of the Convention in United States courts under this chapter?",
     "required"),
    ("t9/s306", "In the event the rules of procedure",
     "All amendment and regulatory conditions are met. How does the passage classify the Secretary prescribing that the changes take effect?",
     "permitted"),
    ("t11/s105", "Notwithstanding subsection (a) of this section, a court",
     "How does the passage classify the court appointing a receiver in a case under this title?",
     "prohibited"),
    ("t11/s110", "A bankruptcy petition preparer shall not execute",
     "How does the passage classify a bankruptcy petition preparer signing a document on the debtor's behalf?",
     "prohibited"),
    ("t11/s111", "Not later than 30 days after any final decision",
     "An interested person applies on day ten after the specified decision. How does the passage classify seeking review in the appropriate court?",
     "permitted"),
    ("t15/s4902", "Any member of the Committee may appoint",
     "How does the passage classify a member appointing a substitute to serve on the Committee?",
     "permitted"),
    ("t15/s4904", "The Secretary shall regularly consult",
     "How does the passage classify the Secretary consulting these groups regularly about the adequacy of trade information?",
     "required"),
    ("t15/s4907", "The Secretary shall manage the Data Bank",
     "How does the passage classify managing the Data Bank to provide the most appropriate retrieval system possible?",
     "required"),
    ("t15/s6403", "The Council, if established, shall reimburse",
     "The Council has been established. How does the passage classify reimbursing the qualified organizations for those accounting and documentation costs?",
     "required"),
    ("t15/s6406", "The Council may bring suit",
     "How does the passage classify the Council bringing a federal suit to enforce its assessment?",
     "permitted"),
    ("t15/s7215", "Hearings under this section shall not be public",
     "The Board has made no order opening the hearing. How does the passage classify holding it in public?",
     "prohibited"),
    ("t15/s8202", "No State other than an insured’s home State",
     "How does the passage classify a different State imposing this licensing requirement for the insured's coverage?",
     "prohibited"),
    ("t17/s1202", "No person shall knowingly and with the intent",
     "How does the passage classify knowingly supplying false copyright management information to conceal infringement?",
     "prohibited"),
    ("t17/s1203", "Any person injured by a violation",
     "How does the passage classify a person injured by a section 1202 violation suing over it in the proper federal district court?",
     "permitted"),
    ("t28/s471", "There shall be implemented by each",
     "How does the passage classify each United States district court implementing the specified plan?",
     "required"),
    ("t28/s475", "After developing or selecting a civil justice",
     "The court selected a plan. How does the passage classify assessing its civil and criminal dockets every year for the stated purpose?",
     "required"),
    ("t28/s1445", "A civil action in any State court arising under the workmen’s",
     "How does the passage classify transferring this state workers' compensation action to a federal district court by removal?",
     "prohibited"),
    ("t28/s1714", "The court may not approve a proposed settlement",
     "Some class members would receive more solely because they live closer to the court. How does the passage classify approving the settlement?",
     "prohibited"),
    ("t28/s1734", "Where a certified copy is not available",
     "No certified copy is available. How does the passage classify an interested person without fault filing the stated verified application?",
     "permitted"),
    ("t28/s1737", "Any person to whose custody the bond",
     "The request is proper and the fee is paid. How does the passage classify the bond custodian furnishing certified copies?",
     "required"),
    ("t28/s1741", "An official record or document of a foreign country",
     "How does the passage classify using a properly authenticated summary as evidence of a foreign official record?",
     "permitted"),
    ("t35/s284", "When the damages are not found by a jury",
     "A jury did not determine damages. How does the passage classify the court assessing them?",
     "required"),
    ("t35/s294", "If the required notice is not filed",
     "The original filing is missing. How does the passage classify a party to the proceeding providing that notice to the Director?",
     "permitted"),
    ("t35/s298", "The failure of an infringer to obtain",
     "How does the passage classify using the failure to obtain counsel's advice to prove willful infringement?",
     "prohibited"),
)


def cases(test_path: Path) -> list[dict]:
    with test_path.open(encoding="utf-8") as stream:
        sections = {row["section"]: row["text"] for row in map(json.loads, stream)}
    items = []
    for location, anchor, question, label in _ITEMS:
        section = f"/us/usc/{location}"
        text = sections[section]
        if text.count(anchor) != 1:
            raise ValueError(f"Missing or ambiguous source in {section}")
        start = text.index(anchor)
        end = text.index(".", start) + 1
        quote = text[start:end]
        if not quote.endswith(".") or quote not in text:
            raise ValueError(f"Incomplete excerpt in {section}")
        prompt = (
            'Assume this passage governs and no unmentioned exception applies. '
            f'"{quote}" {question}'
        )
        items.append({"id": "usc-" + location.replace("/", "-"), "section": section,
                      "quote": quote, "prompt": prompt, "label": label})
    if len({item["section"] for item in items}) != len(items):
        raise ValueError("A section is repeated")
    if Counter(item["label"] for item in items) != {"permitted": 8, "prohibited": 8, "required": 8}:
        raise ValueError("Unexpected label distribution")
    return items
