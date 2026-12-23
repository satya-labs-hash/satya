"""0.5 blind text-reading set. No model scores or previous answers enter these cases.

Only the quoted text and the facts stated in the question count. Labels concern
the named action, not an interpretation of other sections or present-day law.
Questions are project annotations, not lawyer-reviewed opinions. They include
old deadlines in their original statutory setting. A missing condition leaves a
claim unsupported; it does not by itself reverse an obligation or permission.
"""
from collections import Counter
import json
from pathlib import Path

from tokenizers import Tokenizer

from cases01 import SUFFIX
from route04 import MARK
from statutes04 import cases as earlier_cases

# Section, unique beginning of the quoted sentence, outcome + question.
# There are no generated names, lexical templates or default labels.
# Distinct questions about the same sentence share one group with its distractor.
_BLOCKS = (
    (
        ("t15/s4903", "The Committee shall advise", (
            ("required", "Advice is appropriate here. How does the passage treat the Committee advising the Secretary of Commerce on the structure of the National Trade Data Bank?"),
            ("unknown", "Advice is appropriate here. How does the passage treat the Committee advising the Secretary of Commerce on the structure of a national patent registry?"),
        )),
        ("t15/s4911", "Except as provided in section 4908", (
            ("unknown", "Section 4908 does not apply. What does the text say about reading this chapter as independently authorizing collection of data from other Federal agencies?"),
            ("prohibited", "Section 4908 does not apply. What does the text say about reading this chapter as independently authorizing the Federal Government to collect information from private citizens?"),
        )),
    ),
    (
        ("t15/s7241", "Nothing in this section shall be interpreted", (
            ("prohibited", "An issuer moved its corporate domicile abroad from the United States. How is interpreting this section to let the move reduce the legal force of the required statement treated?"),
            ("unknown", "An issuer moved its corporate domicile abroad from the United States. How is interpreting this section to let the move extend the deadline for filing a tax return treated?"),
        )),
        ("t15/s7265", "The Commission shall—", (
            ("required", "What does the provision say about the Commission proposing the implementing rules within 90 days after July 30, 2002?"),
            ("unknown", "What does the provision say about the Commission sending a study of the implementing rules to Congress within 90 days after July 30, 2002?"),
        )),
    ),
    (
        ("t15/s719m", "There is hereby authorized", (
            ("unknown", "For fiscal year 1979, how does the excerpt classify appropriating funds for the work of a state inspector appointed by a governor?"),
            ("permitted", "For fiscal year 1979, how does the excerpt classify appropriating the sums needed for the work of the Federal inspector appointed as specified under section 719e?"),
        )),
        ("t15/s719l", "Nothing in this chapter, and no action", (
            ("prohibited", "What status does the text give to implying an exemption from an antitrust provision on the strength of an action under this chapter?"),
            ("unknown", "What status does the text give to implying an exemption from a zoning ordinance on the strength of an action under this chapter?"),
        )),
    ),
    (
        ("t15/s3112", "In any countercyclical efforts undertaken", (
            ("required", "A countercyclical effort is underway. What is the status of the President considering the described triggering mechanism for implementing and phasing out the program?"),
            ("unknown", "A countercyclical effort is underway. What is the status of the President submitting the described triggering mechanism to a referendum?"),
        )),
        ("t15/s3114", "Any regional employment proposal", (
            ("unknown", "In a regional employment proposal, what does the passage establish about the President including an analysis of the voting records of local officials?"),
            ("required", "In a regional employment proposal, what does the passage establish about the President including an analysis of the influence of the listed Federal policies on the movement of jobs out of chronic high unemployment regions?"),
        )),
    ),
    (
        ("t15/s3131", "Nothing in this subchapter shall be construed", (
            ("prohibited", "How is construing the subchapter to bar a congressional committee from considering legislation that advances the goals of the chapter treated?"),
            ("unknown", "How is construing the subchapter to bar a city council from considering legislation that advances the goals of the chapter treated?"),
        )),
        ("t15/s3102", "Not later than one year after October 27", (
            ("required", "How does the text address the Senate Committee on Labor and Human Resources conducting the study and sending its report to the Senate Committee on Rules and Administration by the specified deadline?"),
            ("unknown", "How does the text address the Senate Committee on Labor and Human Resources sending a second copy of its report to the President by the specified deadline?"),
        )),
    ),
    (
        ("t35/s281", "A patentee shall have", (
            ("unknown", "What does the text establish about a patentee choosing to pursue a civil remedy for infringement of a trademark?"),
            ("permitted", "What does the text establish about a patentee choosing to pursue a civil remedy for infringement of the patentee's own patent?"),
        )),
        ("t35/s295", "In actions alleging infringement", (
            ("required", "In a covered process patent action both court findings have been made. How does the passage treat placing the burden of showing the process was not used on the party asserting that fact?"),
            ("unknown", "In a covered process patent action, the court made only the first finding. How does the passage treat placing the burden of showing the process was not used on the party asserting that fact?"),
        )),
    ),
    (
        ("t15/s7263", "Nothing in section 401", (
            ("unknown", "What is the status of applying the Commission's rules under section 404 to an investment company whose registration status is not known?"),
            ("prohibited", "What is the status of applying the Commission's rules under section 404 to an investment company registered under section 80a–8?"),
        )),
        ("t15/s7261", "The Commission shall, not later than 1 year", (
            ("required", "For covered issuers, how does the passage treat the Commission completing the specified study of filings within one year of the effective date of adoption of the disclosure rules?"),
            ("unknown", "For covered issuers, how does the passage treat the Commission publishing the specified study in a trade magazine within one year of the effective date of adoption of the disclosure rules?"),
        )),
    ),
    (
        ("t15/s4503", "The amount that remains from the excess", (
            ("required", "All fiscal year disbursements under section 4502(d) are complete. How is the Treasury Secretary depositing the remaining excess amount in the Treasury's general fund treated?"),
            ("unknown", "All fiscal year disbursements under section 4502(d) are complete. How is the Treasury Secretary publishing a list of the recipients treated?"),
        )),
        ("t15/s4506", "The requirements of section 4502(d)", (
            ("unknown", "How does the passage treat continuing to apply section 4502(d) to the use of funds from an unrelated grant program?"),
            ("required", "How does the passage treat continuing to apply section 4502(d) to the use of restitutionary amounts received under this chapter while those funds remain available?"),
        )),
    ),
    (
        ("t9/s305", "When the requirements for application", (
            ("required", "Both Conventions qualify and a majority of the arbitration parties are citizens of member States of the Organization of American States that ratified the Inter-American Convention. There is no contrary agreement. How is applying the Inter-American Convention treated?"),
            ("unknown", "Both Conventions qualify but the citizenship of the arbitration parties is unknown. There is no contrary agreement. What follows about applying the Inter-American Convention?"),
        )),
    ),
    (
        ("t15/s719g", "Any certificate, right-of-way, permit, lease, or other authorization issued", (
            ("required", "A permit falls under subsection (a). A condition is required by law and has not been waived. How is including that condition in the permit treated?"),
            ("permitted", "A permit falls under subsection (a). An optional condition allowed by law would not change the system or interfere with construction or initial operation. How is including that condition in the permit treated?"),
            ("prohibited", "A permit falls under subsection (a). An otherwise lawful optional condition would compel a change in the basic nature and general route of the approved system. How is the Federal agency including that condition treated?"),
        )),
    ),
    (
        ("t15/s8204", "A State may not—", (
            ("prohibited", "A foreign nonadmitted insurer is on the specified NAIC list and is domiciled abroad. How is the State barring a surplus lines broker from placing nonadmitted insurance with that insurer treated?"),
            ("unknown", "A foreign nonadmitted insurer is not on the specified NAIC list and is domiciled abroad. How is the State barring a surplus lines broker from placing nonadmitted insurance with that insurer treated?"),
        )),
    ),
    (
        ("t15/s8205", "A surplus lines broker seeking", (
            ("unknown", "A surplus lines broker made the specified disclosure to an exempt commercial purchaser. The purchaser requested the nonadmitted placement only orally. How is the State requiring the broker to conduct the described search treated?"),
            ("prohibited", "A surplus lines broker made the specified disclosure to an exempt commercial purchaser. The purchaser then requested the nonadmitted placement in writing. How is the State requiring the broker to conduct the described search treated?"),
            ("unknown", "The specified disclosure and subsequent written request for nonadmitted coverage are complete. What does the text establish about the surplus lines broker voluntarily conducting the search for the exempt commercial purchaser?"),
        )),
    ),
    (
        ("t28/s1732", "If any business, institution", (
            ("permitted", "A business routinely kept a record and accurately copied it on microfilm in the regular course of business. No law requires preservation. How is destroying the original in the regular course of business treated?"),
            ("unknown", "A business routinely kept a record and accurately copied it on microfilm in the regular course of business. The duty to preserve it is unresolved. How is destroying the original in the regular course of business treated?"),
        )),
    ),
    (
        ("t15/s2906", "The Secretary shall prepare and submit", (
            ("unknown", "What does the passage establish about the Secretary submitting the report on the preceding fiscal year to every State governor by March 31?"),
            ("required", "What does the passage establish about the Secretary submitting the report on the preceding fiscal year to the President and the authorizing congressional committees by March 31?"),
        )),
    ),
    (
        ("t15/s7245", "Not later than 180 days after July 30", (
            ("required", "How does the text treat the Commission issuing the specified professional conduct rules within the 180-day period?"),
            ("unknown", "How does the text treat the Commission publishing a directory of the attorneys within the 180-day period?"),
        )),
    ),
    (
        ("t15/s2908", "In addition to any other funds otherwise", (
            ("permitted", "What status does the text give to appropriating 60 million dollars to the Secretary for the chapter's purposes for the fiscal year ending September 30, 1980?"),
            ("required", "For the fiscal year ending September 30, 1981, how does the text treat making at least $2,653,000 of the stated amount directly available to the National Climate Program Office as a separate budget item?"),
            ("unknown", "For the fiscal year ending September 30, 1982, how does the text treat making at least $2,653,000 directly available to the National Climate Program Office as a separate budget item?"),
        )),
    ),
)


def _extract(text, start):
    if text.count(start) != 1:
        raise ValueError("Missing or ambiguous sentence start: " + start)
    pos = text.index(start)
    end = text.index(".", pos) + 1
    if end != len(text) and text[end] != " ":
        raise ValueError("Invalid sentence end: " + start)
    return text[pos:end]


def cases(root):
    root = Path(root)
    directory = root / "satya0-v1/data"
    test = directory / "test.jsonl"
    corpus = {r["section"]: r["text"] for r in map(json.loads, test.read_text().splitlines())}
    archived = {
        row["section"] for key in ("old_law", "law_actor", "law_action", "final_law_actor", "final_law_action")
        for row in json.loads((root / "satya03c/eval/second" / (key + ".json")).read_text())
    }
    prior = {ref for r in earlier_cases(test) for ref in r["sections"]}
    if len(archived) != 108 or len(prior) != 40 or archived & prior:
        raise ValueError("Unexpected earlier section sets")
    excluded = archived | prior
    tok = Tokenizer.from_file(str(root / "satya03c/data/tokenizer.json"))
    other = " ".join((directory / (name + ".jsonl")).read_text().casefold()
                     for name in ("train", "valid"))
    rows = []
    seen = set()
    for number, block in enumerate(_BLOCKS, 1):
        refs = ["/us/usc/" + entry[0] for entry in block]
        quotes = [_extract(corpus[s], entry[1]) for s, entry in zip(refs, block, strict=True)]
        passage = " ".join(quotes)
        if MARK.split(passage) != quotes:
            raise ValueError("Sentence offsets do not match")
        for j, (section, quote, entry) in enumerate(zip(refs, quotes, block, strict=True), 1):
            if section in excluded or section in seen or quote.casefold() in other:
                raise ValueError("Section or sentence reused: " + section)
            seen.add(section)
            for label, question in entry[2]:
                size = len(tok.encode(passage + " " + question + SUFFIX).ids)
                if size > 242:
                    raise ValueError(f"Input too long: {section}, {size} tokens")
                rows.append(dict(id=f"usc05-{number:02d}",
                                 category="law_pair" if len(refs) == 2 else "law_single",
                                 passage=passage, question=question, label=label,
                                 sources=[] if label == "unknown" else [j],
                                 sections=refs.copy(), quotes=quotes.copy()))
    if len(seen) != 24 or len({(r["passage"], r["question"]) for r in rows}) != len(rows):
        raise ValueError("Wrong section count or duplicated question")
    return rows


if __name__ == "__main__":
    import sys
    items = cases(Path(sys.argv[1]))
    print(len(items), len({r["id"] for r in items}), len({s for r in items for s in r["sections"]}))
    print(Counter(r["label"] for r in items), Counter(r["category"] for r in items))

