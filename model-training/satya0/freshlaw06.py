"""Second locked holder test: new Title 5 sections, same paired inference task.

The only variable in each question pair is the actor. One supplied sentence
supports the answer to one question, and leaves the other unanswered. A holder
span is always the person or body named in that sentence for the tested action,
including any qualifier needed to identify that role. It is evaluation metadata,
never an input to a model. Character offsets are half-open within each quote.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from tokenizers import Tokenizer

from .cases01 import SUFFIX
from .holdlaw06 import MARK, NS, OLD, URL, ZIP_SHA, normalized, fingerprint

PREVIOUS = {**{"satya05/"+key: value for key, value in OLD.items()},
            "satya06/holdlaw-source": "740b613677549c47e6fb8445a35b101489943f191099fe3a554212057f8bf0e3"}

# Each row gives the identifier, unique quote prefix, exact normative actor,
# kind of contrast, identical question frame, covered actor, and alternative.
REQUIRED = (
    ("5756/b/2", "The Administrator shall establish", "The Administrator", "consultation",
     "The consultation has taken place. What does the passage say about {} setting the limit?",
     "the Administrator", "the Director of the Office of Management and Budget"),
    ("6506/d/1", "Each year the Chief Human", "the Chief Human Capital Officer of each executive agency", "consultation",
     "Following the consultation, what is the rule for {} sending the annual report on telework efforts to the Council's Chair and Vice Chair?",
     "the agency's Chief Human Capital Officer", "the agency's Telework Managing Officer"),
    ("13107/b/3/D", "The Judicial Conference, in", "The Judicial Conference", "consultation",
     "What does this sentence establish about {} issuing regulations on when and how to redact after consultation?",
     "the Judicial Conference", "the Department of Justice"),
    ("3312/b", "When the Office has completed", "the Office", "recipient",
     "The physical disability review is over. What does the sentence say about {} sending the Office's findings to the preference eligible?",
     "the Office that conducted the review", "the appointing authority"),
    ("413/a/3", "If the Attorney General exercises", "the Attorney General", "near_office",
     "The Attorney General has used a power in paragraph (1). How is {} notifying the Inspector General of the reasons in writing treated?",
     "the Attorney General", "the Deputy Attorney General"),
    ("416/c/1", "In accordance with paragraph", "the Inspector General", "review",
     "Under paragraph (2), what is the status of {} assessing whether the complaint reported under subsection (b) appears credible?",
     "the Inspector General", "the official who submitted the complaint"),
    ("417/e", "The head of each such office", "The head of each such office or bureau", "scope",
     "What does the text say about {} promptly reporting the bureau's significant activities to the Inspector General?",
     "the official who heads that bureau", "the bureau's public affairs adviser"),
    ("565/c", "The agency shall provide", "The agency", "recipient",
     "What is the rule for {} furnishing technical assistance as part of the administrative support for the negotiated rulemaking committee?",
     "the agency", "an outside adviser to the committee"),
    ("573/e", "The parties in a dispute", "The parties in a dispute resolution proceeding", "beneficiary",
     "How does the passage treat {} agreeing on compensation for the neutral that is fair and reasonable to the Government?",
     "the parties to the dispute resolution proceeding", "the neutral's employer"),
    ("8439/b/3", "The public accountant shall", "The public accountant", "near_office",
     "What does this say about {} forwarding a report on the examination, including the accountant's determination, to the Board?",
     "the public accountant", "the Board's internal auditor"),
)

PERMITTED = (
    ("314/a", "Agency officials engaged", "Agency officials engaged in statistical activities", "scope",
     "What is the status of {} consulting the specified statistical official when necessary?",
     "agency officials who do statistical work", "agency officials whose duties exclude statistical work"),
    ("555/b", "A party is entitled to appear", "A party", "standing",
     "What does the text say about {} appearing in person in the agency proceeding?",
     "a party to the proceeding", "a nonparty observer"),
    ("569/a", "An agency that is considering", "An agency that is considering, planning, or conducting a negotiated rulemaking", "scope",
     "What does this establish about {} consulting the specified committee for information and assistance?",
     "an agency planning a negotiated rulemaking", "a trade association interested in the rulemaking"),
    ("3161/c", "Upon the request of the head", "the head of any department or agency of the Government", "requester",
     "The temporary organization's head has requested help. How is {} detailing the department's staff to that organization without reimbursement treated?",
     "the head of the government department", "the head of the temporary organization"),
    ("5335/c", "If the determination is affirmed", "the employee", "standing",
     "Reconsideration left the determination in place. What is the rule for {} taking an appeal to the Merit Systems Protection Board?",
     "the employee concerned", "the employee's supervisor acting on her own behalf"),
    ("5711/b/1", "Under an approved test program", "an agency", "beneficiary",
     "Under an approved test program, what does this establish about {} offering an employee the choice to waive a payment authorized by this subchapter?",
     "an agency", "a private contractor serving that agency"),
    ("7532/a", "Within 30 days after the notification", "the suspended employee", "scope",
     "Within 30 days of notification, how does the text treat {} sending the designated official an affidavit arguing for the suspended employee's return to duty?",
     "the employee who was suspended", "a colleague of the suspended employee"),
    ("8124/b/1", "At the hearing, the claimant", "the claimant", "standing",
     "What does the sentence establish about {} presenting additional evidence supporting the claim at the hearing?",
     "the person making the claim", "a witness who did not make the claim"),
    ("9902/f/6/B", "If the employment is within", "the Secretary", "authority",
     "The position is with the Department of Defense and there is only one qualified applicant available. How does this treat {} waiving repayment?",
     "the Secretary", "the hiring manager"),
    ("13106/d/2", "The supervising ethics office", "The supervising ethics office", "authority",
     "In extraordinary circumstances, what is the status of {} waiving the filing fee under this subsection?",
     "the ethics office responsible for supervision", "a different ethics office with no supervisory role"),
)

PROHIBITED = (
    ("420/b/2/B", "The Inspector General of each", "The Inspector General of each Federal agency and designated Federal entity", "authority",
     "The person who filed a report under this paragraph has not consented and disclosure is avoidable. What does the text say about {} revealing that person's identity?",
     "the Federal agency's Inspector General", "the Federal agency's press secretary"),
    ("1202/b", "Any new member serving", "Any new member serving only a portion of a seven-year term in office", "scope",
     "There has been no reappointment and no successor has qualified. How does this treat {} staying in office more than a year past the term's expiration?",
     "a new member who served only part of a seven-year term", "a member who served the entire seven-year term"),
    ("3319/c/6/A", "Notwithstanding paragraphs", "an appointing official", "authority",
     "The applicable requirements in sections 3317(b) and 3318(c) are unmet. How does this treat {} passing over a preference eligible in the category being used for selection?",
     "an official making the appointment", "a screening officer without appointment authority"),
    ("5702/a/2", "The Secretary of Defense shall", "The Secretary of Defense", "near_office",
     "What does the passage say about {} changing the locality's daily allowance because of how long a Defense Department employee travels there?",
     "the Secretary of Defense", "the Deputy Secretary of Defense"),
    ("7703/d/1", "If the Director did not intervene", "the Director", "review",
     "The Director did not intervene and never requested reconsideration. What is the status of {} petitioning for review of the Board decision under this section?",
     "the Director", "a party other than the Director"),
    ("8343/d", "An individual who has been paid", "An individual who has been paid the voluntary contribution account", "scope",
     "No separation from service has occurred. What does this sentence establish about {} depositing additional sums under this section?",
     "an individual who received the voluntary contribution account payout", "an individual whose voluntary contribution account has never been paid out"),
    ("8902a/h/2", "The district court shall not", "The district court", "review",
     "The record as a whole provides substantial support for the Office's findings and there was no abuse of discretion. How does this treat {} setting aside the Office's decision?",
     "the district court", "an appellate court"),
    ("9005/b/1", "No tax, fee, or other", "the District of Columbia", "passive",
     "What does the sentence establish about {} directly collecting a fee on a premium paid for an insurance policy under this chapter?",
     "the District of Columbia", "a private insurer acting solely for itself"),
    ("8440e/e/2", "The amount contributed", "the Secretary concerned", "beneficiary",
     "What is the status of {} contributing six percent of a full TSP member's basic pay for a pay period under this subsection for that member's benefit?",
     "the Secretary concerned", "the full TSP member"),
    ("9202/a", "Except as provided in subsections", "an employee of an agency", "scope",
     "Neither exception applies. What does the provision say about {} asking a civil service applicant to disclose criminal history before a conditional offer?",
     "an employee of the agency", "an outside recruiter who is not an agency employee"),
)


def cases(root):
    root = Path(root)
    archive = root / "satya05/extra-source" / URL.split("/")[-1]
    if sha256(archive.read_bytes()).hexdigest() != ZIP_SHA:
        raise ValueError("Title 5 archive changed")
    with ZipFile(archive) as z:
        title = ET.fromstring(z.read("usc05.xml"))
    if (title.get("identifier") != "/us/usc/t5"
            or title.findtext(NS+"meta/"+NS+"docPublicationName") != "Online@119-149"
            or title.findtext(NS+"meta/{http://purl.org/dc/elements/1.1/}publisher") != "OLRC"):
        raise ValueError("Unexpected publication")

    sections, quotes, questions = set(), set(), set()
    for folder, digest in PREVIOUS.items():
        data = (root/folder/"source.json").read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError("Previous holdout changed")
        for entry in json.loads(data)["sections"]:
            sections.add("/".join(entry["locator"].split("/")[:5]))
            quotes.add(normalized(entry["quote"]))
    if len(sections) != 87 or len(quotes) != 87:
        raise ValueError("Expected 87 distinct previous sections and sentences")

    bank = root / "satya0-v1/data"
    corpus = "\n".join(normalized(json.loads(line)["text"])
                       for split in ("train", "valid", "test")
                       for line in (bank/(split+".jsonl")).read_text().splitlines())
    tok = Tokenizer.from_file(str(bank/"tokenizer.json"))
    rows = []
    for label, group in [("required", REQUIRED), ("permitted", PERMITTED), ("prohibited", PROHIBITED)]:
        for key, prefix, holder, kind, template, actor, alternate in group:
            locator = "/us/usc/t5/s" + key
            sid = "/".join(locator.split("/")[:5])
            parent, = title.findall(f".//{NS}section[@identifier='{sid}']")
            node, = [n for n in parent.iter() if n.get("identifier") == locator]
            content, = node.findall(NS+"content")
            raw = "".join(content.itertext())
            quote, = [s for s in MARK.split(raw) if s.startswith(prefix)]
            if (sid in sections or normalized(quote) in quotes or normalized(quote) in corpus
                    or raw.count(quote) != 1 or not quote.endswith(".")):
                raise ValueError("Invalid or repeated source at " + locator)
            if template.count("{}") != 1 or actor == alternate or holder not in quote:
                raise ValueError("Invalid substitution or holder at " + locator)
            # Prefer the main clause to an earlier or later mention of the same party.
            start = quote.index(holder)
            if key in {"413/a/3", "7703/d/1"}:
                start = quote.index(holder, start + len(holder))
            sections.add(sid)
            quotes.add(normalized(quote))
            i = len(rows) // 2
            variants = [(actor, label), (alternate, "unknown")]
            for value, answer in variants[::1 if i % 2 else -1]:
                question = template.format(value)
                if (normalized(question) in questions or normalized(question) in corpus
                        or len(tok.encode(quote + " " + question + SUFFIX).ids) > 250):
                    raise ValueError("Repeated or overlong question at " + locator)
                questions.add(normalized(question))
                rows.append(dict(id=f"freshlaw6-{i+1:02}", category="holder_"+kind,
                                 passage=quote, question=question, label=answer,
                                 sources=[] if answer == "unknown" else [1], sections=[sid],
                                 holder=holder, holder_start=start, holder_end=start+len(holder),
                                 locator=locator, url=URL))
    if (len(sections) != 117 or len(questions) != 60 or
            Counter(r["label"] for r in rows) != dict(permitted=10, required=10, prohibited=10, unknown=30)):
        raise ValueError("Invalid holdout totals")
    return rows


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows = cases(root)
    out = root / "satya06b/freshlaw-source/source.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    info = dict(url=URL, sha256=ZIP_SHA, publisher="OLRC", release="119-149", title=5,
                previous_manifests=PREVIOUS, cases_sha256=fingerprint(rows),
                offsets="Python characters [start,end) in quote",
                sections=[dict(id=r["id"], locator=r["locator"], quote=r["passage"],
                               holder=r["holder"], holder_start=r["holder_start"],
                               holder_end=r["holder_end"]) for r in rows[::2]])
    out.write_text(json.dumps(info, ensure_ascii=False, indent=2)+"\n")
    print(len(rows), len(info["sections"]), Counter(r["label"] for r in rows))
    print(Counter(r["category"] for r in rows))
    print("cases", info["cases_sha256"])
    print("source", sha256(out.read_bytes()).hexdigest())
