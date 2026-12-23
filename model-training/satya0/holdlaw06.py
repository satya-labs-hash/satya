"""Frozen single-sentence evaluation. Only the questioned actor changes.

This set is never an input to fitting or model selection. Labels describe the
quoted language alone. "unknown" means this sentence does not assign that
power, duty or prohibition to the other actor. The holder span is the source's
normative actor for the tested act in BOTH variants, not the alternative actor.
Offsets are half-open Python character offsets, relative to the verbatim quote.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from tokenizers import Tokenizer

from .cases01 import SUFFIX

URL = "https://uscode.house.gov/download/releasepoints/us/pl/119/149/xml_usc05@119-149.zip"
ZIP_SHA = "3e742d0400b7f80429955a804face5bfb03ff1c01b66d6c89a5aef4e29ebeeea"
OLD = {
    "extra-source": "a1831119a437dacdf5e88be777a8bf030b24b7240e545b64160a3928be8e1581",
    "balanced-source": "881f5205a5325063bba3bbe53f63abcb5f6ae6fed54dec6939f827a40e9011d2",
}
NS = "{http://xml.house.gov/schemas/uslm/1.0}"
MARK = re.compile(r'(?<=[.!?])\s+|(?<=[.!?]["”])\s+')

# Each tuple identifies one source, a precise passage span, the reasoning
# challenge, one question template, and TWO manually chosen actor expressions.
# The literal span is always selected by its first occurrence in the sentence.
REQUIRED = (
    ("306/d", "The agency shall consult", "The agency", "consultation",
     "What does this say about {} consulting the appropriate congressional committees at least once every two years?",
     "the agency", "the agency's outside legal adviser"),
    ("313/a", "The head of each agency", "The head of each agency", "appointment",
     "What is the status of {} designating a senior employee as the agency's Evaluation Officer?",
     "the agency head", "the agency's outgoing Evaluation Officer"),
    ("315/f", "The Advisory Committee shall", "The Advisory Committee", "recipient",
     "How does the passage treat {} making the annual report on the committee's activities and findings public?",
     "the Advisory Committee", "the Director"),
    ("421/b", "Within 30 days after receipt", "the Inspector General of the Department of Energy", "near_office",
     "What does the text say about {} sending the appropriate congressional committees a statement on the exercise within 30 days of receiving the notice?",
     "the Department of Energy's Inspector General", "the Department of Energy's Deputy Inspector General"),
    ("903/b", "The President shall also submit", "The President", "requester",
     "Congress requires more background to consider the plan. What does the sentence say about {} submitting that information?",
     "the President", "Congress"),
    ("1006/b/3", "Upon completion of the review", "the Administrator", "near_office",
     "Once the review ends, what does the provision say about {} recommending the action the Administrator favors to the President and either the agency head or Congress?",
     "the Administrator", "the Deputy Administrator"),
    ("1102/d", "Each Associate Director", "the Director", "passive",
     "How does the text treat {} appointing each Associate Director?",
     "the Director", "the Deputy Director"),
    ("1507/b", "Testimony shall be reduced", "the deponent", "passive",
     "What is the rule for {} signing the written record of the testimony?",
     "the deponent", "the person taking the deposition"),
    ("3171/c", "The Program shall be administered", "a Director", "passive",
     "What does this provision establish about {} administering the Program?",
     "the appointed Director", "the Administrator"),
    ("8423/c", "The Board of Actuaries shall", "The Board of Actuaries", "counterparty",
     "Under this sentence, what is the status of {} reviewing the Office's computations?",
     "the Board of Actuaries", "the Office"),
    ("8469/d", "Any amount erroneously withheld", "the State", "passive",
     "The Office mistakenly withheld annuity funds and paid them to a State. What does this say about {} repaying the amount under the Office's regulations?",
     "that State", "the Office"),
    ("9008/b", "The Office shall provide for", "The Office", "consultation",
     "How does this treat {} arranging periodic coordinated enrollment, promotion and education efforts in consultation with the carriers?",
     "the Office", "the Office's outside consultant"),
    ("13121/b", "There shall be at the head", "the President", "passive",
     "With the Senate's advice and consent, what is the rule for {} appointing the Director of the Office of Government Ethics?",
     "the President", "the Vice President"),
)

PERMITTED = (
    ("411/a", "The Chairperson of the Federal", "The Chairperson of the Federal Deposit Insurance Corporation", "delegation",
     "How does the text treat {} delegating the specified authority to the Vice Chairperson of the corporation's Board of Directors?",
     "the Chairperson of the Federal Deposit Insurance Corporation", "the General Counsel of the Federal Deposit Insurance Corporation"),
    ("424/d/7/E/iii/II", "Subject to any other provision", "the Integrity Committee", "recipient",
     "No other law bars disclosure. What is the status of {} giving a Member of Congress a report written by the Integrity Committee?",
     "the Integrity Committee", "a Member of Congress who received it"),
    ("1005/a", "The President may delegate", "The President", "delegation",
     "What does the passage establish about {} delegating responsibility for evaluating all public recommendations made to the President by Presidential advisory committees?",
     "the President", "a Presidential advisory committee"),
    ("3330f/f/6", "The Director may designate", "The Director", "appointment",
     "What does this say about {} designating two agencies to help develop and operate the covered website?",
     "the Director", "a participating agency"),
    ("3375/b", "The head of the Federal agency", "The head of the Federal agency concerned", "counterparty",
     "A State employee is on assignment with the Federal agency. What is the status of {} waiving all of the right of recovery under this subsection?",
     "the head of the Federal agency", "the head of the State agency"),
    ("3383/c", "The board may approve", "The board", "counterparty",
     "What does this provision say about {} rescinding the Secretary's determination?",
     "the board", "the Secretary"),
    ("9501/c", "Such written agreement", "the Federal Services Impasses Panel", "passive",
     "How does the passage treat {} imposing the written agreement under section 7119?",
     "the Federal Services Impasses Panel", "the Federal Labor Relations Authority"),
    ("4115", "The Office, on request", "The Office", "recipient",
     "A request has been made. How does the text treat {} making the information available to Congress?",
     "the Office", "an agency that received the information"),
    ("7104/f/1", "The General Counsel may be removed", "the President", "passive",
     "What does this say about {} removing the General Counsel at any time?",
     "the President", "the Vice President"),
    ("7105/d", "The Authority may delegate", "The Authority", "delegation",
     "What is the status of {} delegating the power to perform necessary duties to employees appointed under this subsection?",
     "the Authority", "an officer appointed under this subsection"),
    ("7312", "The Office, on written request", "The Office", "requester",
     "The agency head has made a written request. How is {} determining the removed individual's eligibility for employment in a different agency treated?",
     "the Office", "the agency head"),
    ("8347/f", "The Board may recommend", "The Board", "recipient",
     "How does this treat {} recommending to Congress the changes the Board considers necessary to protect the public interest and maintain a sound System?",
     "the Board", "the Office"),
    ("9809/g/1", "The repayment period may", "the Administrator", "passive",
     "An extension is determined to be necessary under the regulations. What does the sentence establish about {} extending the repayment period?",
     "the Administrator", "the Deputy Administrator"),
)

PROHIBITED = (
    ("407/b", "The Inspector General shall not", "The Inspector General", "near_office",
     "An employee complained and did not consent to identification. Disclosure is avoidable. What does this say about {} revealing the employee's identity?",
     "the Inspector General", "the Deputy Inspector General"),
    ("410/a", "The Chairman of the Commission", "The Chairman of the Commission", "delegation",
     "How does this sentence treat {} delegating the specified authority to a Commission employee who is not a member of the Commission?",
     "the Chairman of the Commission", "another member of the Nuclear Regulatory Commission"),
    ("412/a/4", "The Secretary of the Treasury", "The Secretary of the Treasury", "near_office",
     "What does this say about {} exercising a power under paragraph (1) with respect to the Treasury Inspector General for Tax Administration?",
     "the Secretary of the Treasury", "the Deputy Secretary of the Treasury"),
    ("415/d/1", "Except as provided in paragraph", "the head of the designated Federal entity", "counterparty",
     "Paragraph (2) does not apply. What is the status of {} preventing the Inspector General from starting an audit?",
     "the head of the designated Federal entity", "the head of a different Federal entity"),
    ("570", "A rule which is the product", "a court", "passive",
     "The negotiated rule is subject to judicial review. What does the text establish about {} giving it more deference than rules made through other procedures?",
     "a court", "an administrative agency"),
    ("1211/b", "The Special Counsel may not hold", "The Special Counsel", "near_office",
     "No statutory exception or presidential direction applies. How does the sentence treat {} holding a second federal office?",
     "the Special Counsel", "the Deputy Special Counsel"),
    ("3330d/c/2", "A spouse of a disabled", "A spouse of a disabled or deceased member of the Armed Forces", "relative",
     "What is the rule for {} of a deceased member of the Armed Forces receiving a second permanent appointment under this section?",
     "the spouse", "the adult child"),
    ("3704/d", "A private sector organization", "A private sector organization", "counterparty",
     "During an assignment under this chapter, what is the status of {} charging the Federal Government the assigned employee's pay as a direct cost under a Federal contract?",
     "the private sector organization paying the employee", "the public agency receiving the employee"),
    ("5317", "The President may not take", "The President", "near_office",
     "The subchapter fixes the position's pay at a specific rate. What does the provision establish about {} acting on that position under this section?",
     "the President", "the Vice President"),
    ("7123/d", "A court shall not grant", "A court", "counterparty",
     "Temporary relief would interfere with the agency's essential functions. What does this say about {} granting that relief under this section?",
     "a court", "the Authority"),
    ("9807/c/1", "The Administrator may not", "The Administrator", "delegation",
     "How does the passage treat {} delegating this authority?",
     "the Administrator", "the Deputy Administrator"),
    ("8903c/e/1", "Except as provided under paragraph", "a Postal Service Medicare covered annuitant", "coverage",
     "Paragraph (3) does not apply. What is the status of {} enrolling in a Program plan without Medicare part B enrollment?",
     "a Postal Service Medicare covered annuitant", "a nonpostal annuitant"),
    ("6329b/d/3", "An agency may not further", "An agency", "counterparty",
     "Thirty days have passed since the investigative entity completed the investigation. What does the text say about {} further extending the employee's investigative leave under paragraph (1)?",
     "an agency", "a court"),
)


def normalized(text):
    return " ".join(text.casefold().split())


def cases(root):
    root = Path(root)
    prior = root / "satya05"
    bank = root / "satya0-v1/data"
    archive = prior / "extra-source" / URL.split("/")[-1]
    if sha256(archive.read_bytes()).hexdigest() != ZIP_SHA:
        raise ValueError("Title 5 publication changed")
    with ZipFile(archive) as data:
        title = ET.fromstring(data.read("usc05.xml"))
    if (title.get("identifier") != "/us/usc/t5"
            or title.findtext(NS+"meta/"+NS+"docPublicationName") != "Online@119-149"
            or title.findtext(NS+"meta/{http://purl.org/dc/elements/1.1/}publisher") != "OLRC"):
        raise ValueError("Unexpected source or release")
    used = set()
    seen = set()
    for folder, digest in OLD.items():
        raw = (prior / folder / "source.json").read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("Previous test set changed")
        for item in json.loads(raw)["sections"]:
            used.add("/".join(item["locator"].split("/")[:5]))
            seen.add(normalized(item["quote"]))
    if len(used) != 48 or len(seen) != 48:
        raise ValueError("Expected 48 earlier sections and 48 quotes")
    corpus = "\n".join(normalized(json.loads(line)["text"])
                       for split in ("train", "valid", "test")
                       for line in (bank/(split+".jsonl")).read_text().splitlines())
    tok = Tokenizer.from_file(str(bank/"tokenizer.json"))
    rows = []
    questions = set()
    for label, group in [("required", REQUIRED), ("permitted", PERMITTED), ("prohibited", PROHIBITED)]:
        for key, prefix, holder, kind, template, actor, alternate in group:
            locator = "/us/usc/t5/s" + key
            sid = "/".join(locator.split("/")[:5])
            parent, = title.findall(f".//{NS}section[@identifier='{sid}']")
            node, = [n for n in parent.iter() if n.get("identifier") == locator]
            content, = node.findall(NS+"content")
            raw = "".join(content.itertext())
            quote, = [s for s in MARK.split(raw) if s.startswith(prefix)]
            if (sid in used or normalized(quote) in seen or normalized(quote) in corpus
                    or raw.count(quote) != 1 or not quote.endswith(".")):
                raise ValueError("Overlap or incomplete passage at " + locator)
            if template.count("{}") != 1 or actor == alternate or holder not in quote:
                raise ValueError("Invalid contrast or span at " + locator)
            used.add(sid)
            seen.add(normalized(quote))
            start = quote.index(holder)
            i = len(rows) // 2
            variants = [(actor, label), (alternate, "unknown")]
            for value, answer in variants[::1 if i % 2 else -1]:
                question = template.format(value)
                if (normalized(question) in questions or normalized(question) in corpus
                        or len(tok.encode(quote + " " + question + SUFFIX).ids) > 250):
                    raise ValueError("Repeated or overlong question at " + locator)
                questions.add(normalized(question))
                rows.append(dict(id=f"holdlaw6-{i+1:02}", category="holder_"+kind,
                                 passage=quote, question=question, label=answer,
                                 sources=[] if answer == "unknown" else [1], sections=[sid],
                                 holder=holder, holder_start=start, holder_end=start+len(holder),
                                 locator=locator, url=URL))
    if (len(used) != 87 or len(questions) != 78 or
            Counter(r["label"] for r in rows) != dict(permitted=13, required=13, prohibited=13, unknown=39)):
        raise ValueError("Unbalanced or duplicate test set")
    return rows


def fingerprint(rows):
    return sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":")).encode()).hexdigest()


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows = cases(root)
    out = root / "satya06/holdlaw-source/source.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    info = dict(url=URL, sha256=ZIP_SHA, publisher="OLRC", release="119-149", title=5,
                previous_manifests=OLD, cases_sha256=fingerprint(rows),
                offsets="Python characters [start,end) in quote",
                sections=[dict(id=r["id"], locator=r["locator"], quote=r["passage"],
                               holder=r["holder"], holder_start=r["holder_start"],
                               holder_end=r["holder_end"]) for r in rows[::2]])
    out.write_text(json.dumps(info, ensure_ascii=False, indent=2)+"\n")
    print(len(rows), len(info["sections"]), Counter(r["label"] for r in rows))
    print(Counter(r["category"] for r in rows))
    print("cases", info["cases_sha256"])
    print("source", sha256(out.read_bytes()).hexdigest())
