"""Sealed test of English actor equivalence and eligibility, with complete source sentences.

Per provision the same predicate, facts and question frame are used three times.
Direct and equivalent refer to an actor expressly covered by this sentence. A
control changes a party, leaves a qualification unproved, or contradicts a
qualification. Unknown means only that the supplied sentence is insufficient.
Neither the holder, the question kind nor provenance is an input to the model.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import json
import sys

from tokenizers import Tokenizer

from .cases01 import SUFFIX
from .holdlaw07 import HISTORY as FIRST, MARK, NS, URL, ZIP_SHA, fingerprint, normalized


HISTORY = {**FIRST, "satya07/law-source":
           "8202f4d8fb2083914dd062d229a78560540fd002f8a492fc0978e431a7a9f99b"}

# XML locator, literal holder, fixed predicate and context, two expressions
# for one role, contrast, reason for the contrast, optional sentence anchor.
REQUIRED = (
    ("2302/c/3", "The head of each agency",
     "What does this provision establish about {} ensuring that each new agency employee receives the paragraph (2) information no later than 180 days after appointment?",
     "the head of the agency", "the person who leads the agency",
     "a new employee to whom that information is being supplied", "other"),
    ("5304/h/2/C", "the President or the President’s designee",
     "What is the status of {} submitting the detailed justification report with all specified considerations to Congress at least 30 days before the employee receives comparability payments under this subparagraph?",
     "the President's designee", "the person designated by the President",
     "an aide whose designation by the President is unconfirmed", "missing"),
    ("5739/c/1", "An agency authorized to conduct a test program under subsection (a)",
     "How does this text treat {} submitting a report each year to the Administrator on the results of the test program to date?",
     "an agency authorized to conduct the test program under subsection (a)",
     "the agency given authority under subsection (a) to run the test program",
     "an agency whose application for authority under subsection (a) is on file but whose approval status is unknown", "missing"),
    ("6363", "Each agency that establishes a leave bank program under section 6362",
     "What is the rule for {} establishing one or more leave banks in accordance with the Office of Personnel Management's regulations?",
     "the agency that establishes a leave bank program under section 6362",
     "an agency setting up the section 6362 program for leave banks",
     "an agency that has never established a leave bank program under section 6362", "excluded"),
    ("7114/a/4", "Any agency and any exclusive representative in any appropriate unit in the agency",
     "What does the sentence say about {} meeting and negotiating in good faith with the agency through appropriate representatives to reach a collective bargaining agreement?",
     "an exclusive representative in an appropriate unit of the agency",
     "the representative with exclusive status in one of the agency's appropriate bargaining units",
     "a representative in the same unit who does not have exclusive status", "excluded"),
    ("8422/a/1", "The employing agency",
     "How does this treat {} deducting and withholding from each employee's and Member's basic pay the percentage determined in accordance with paragraph (2)?",
     "the employing agency", "the agency that employs the personnel concerned",
     "the bank receiving the employees' pay deposits", "other"),
)

PERMITTED = (
    ("5566/c", "The head of the agency concerned or his designee",
     "How is {} determining the employee's entitlement to pay and allowances under this subchapter, including account credits and charges, treated?",
     "the designee of the head of the agency concerned",
     "the person the relevant agency head has designated",
     "the employee's personal accountant acting solely on the employee's instructions", "other"),
    ("7121/b/2/B", "Any employee who is the subject of any disciplinary action ordered under subparagraph (A)(ii)",
     "What is the status of {} appealing that discipline to the same extent and in the same manner as if the agency had imposed it without arbitration?",
     "an employee subject to disciplinary action ordered under subparagraph (A)(ii)",
     "the worker against whom discipline was ordered under subparagraph (A)(ii)",
     "the arbitrator who ordered the discipline", "other"),
    ("7324/b/1", "An employee described in paragraph (2) of this subsection",
     "No part of the cost is paid with money derived from the United States Treasury. What does this sentence establish about {} engaging in political activity otherwise prohibited by subsection (a)?",
     "an employee described in paragraph (2) of this subsection",
     "a staff member who falls within the category specified by paragraph (2) of this subsection",
     "a staff member whose status under paragraph (2) of this subsection is unspecified", "missing"),
    ("8412/g/2", "An employee or Member entitled to an annuity under this subsection",
     "Under this sentence, how is {} deferring the start of the annuity by written election treated?",
     "an employee entitled to an annuity under this subsection",
     "a worker who has the right to receive this subsection's annuity",
     "an employee who has requested the annuity but whose entitlement under the subsection remains unresolved", "missing"),
    ("8440d/a/1", "A judge of the United States Court of Appeals for Veterans Claims",
     "What does this provision say about {} electing to contribute to the Thrift Savings Fund?",
     "a judge of the United States Court of Appeals for Veterans Claims",
     "a United States Court of Appeals for Veterans Claims judge",
     "a judge serving only on a state appeals court", "excluded"),
    ("8953/a/1", "An employee organization",
     "What follows about {} contracting with a qualified company to participate with that company in its contract with the Office?",
     "an employee organization", "an organization of employees",
     "a business association formed exclusively by employers and not by employees", "excluded"),
)

PROHIBITED = (
    ("579/d", "interested person",
     "The parties have not agreed otherwise. What does the provision establish about {} making an unauthorized ex parte communication to the arbitrator concerning the merits of the proceeding?",
     "an interested person", "someone with an interest in the proceeding",
     "a person who has no interest in the proceeding", "excluded"),
    ("4508/b", "senior politically appointed officer",
     "How does the text treat {} receiving an award under this subchapter during a Presidential election period?",
     "a senior politically appointed officer", "a senior officer who holds a political appointment",
     "a senior officer whose type of appointment is unspecified", "missing"),
    ("5741", "the head of an Executive department or military department",
     "There is no specific statutory authorization. What is the rule for {} authorizing an expenditure to transport a deceased employee's remains?",
     "the head of a military department", "the person at the head of the military department",
     "the private funeral director hired by the deceased employee's family", "other"),
    ("8477/b/2", "fiduciary",
     "What does this sentence say about {} maintaining the indicia of ownership of Thrift Savings Fund assets outside the jurisdiction of the United States district courts?",
     "a fiduciary", "a person acting in a fiduciary capacity",
     "a financial professional whose fiduciary status has not been established", "missing"),
    ("13143/b", "An individual",
     "What does the sentence establish about {} receiving an honorarium during that period?",
     "an individual during a period of service as an employee",
     "a person during a period when they are employed",
     "an individual during a period when they are neither a Member, an officer nor an employee", "excluded"),
    ("8438/f", "The Board, other Government agencies, the Executive Director, an employee, a Member, a former employee, and a former Member",
     "How is {} exercising voting rights associated with the Thrift Savings Fund's ownership of securities treated?",
     "a former employee", "a person who previously worked as an employee and has since left that employment",
     "a private investment firm acting in its own name", "other"),
)


def cases(root):
    root = Path(root)
    archive = root/"satya05/extra-source"/URL.rsplit("/", 1)[-1]
    if sha256(archive.read_bytes()).hexdigest() != ZIP_SHA:
        raise ValueError("Title 5 archive changed")
    with ZipFile(archive) as z:
        title = ET.fromstring(z.read("usc05.xml"))
    if title.get("identifier") != "/us/usc/t5":
        raise ValueError("Unexpected title")

    seen, quotes, questions = set(), set(), set()
    for path, expected in HISTORY.items():
        raw = (root/path/"source.json").read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError("Changed historical source " + path)
        for item in json.loads(raw)["sections"]:
            seen.add("/".join(item["locator"].split("/")[:5]))
            quotes.add(normalized(item["quote"]))
    if len(seen) != 171 or len(quotes) != 171:
        raise ValueError("Previous section count")
    bank = root/"satya0-v1/data"
    corpus = "\n".join(normalized(json.loads(line)["text"])
                       for split in ("train", "valid", "test")
                       for line in (bank/(split+".jsonl")).read_text().splitlines())
    tok = Tokenizer.from_file(str(bank/"tokenizer.json"))
    for path in ("satya05/train.jsonl", "satya05/valid.jsonl", "satya06/train.jsonl",
                 "satya06/valid.jsonl", "satya06c/modifiers.jsonl", "satya06c/live.jsonl"):
        for line in (root/path).read_text().splitlines():
            r = json.loads(line)
            questions.add(normalized(r.get("question", "")))
            quotes.add(normalized(r["passage"]))
            seen.update(r.get("sections", []))

    from .holdlaw07 import cases as first_cases
    questions.update(normalized(r["question"]) for r in first_cases(root))
    rows = []
    for label, records in (("required", REQUIRED), ("permitted", PERMITTED), ("prohibited", PROHIBITED)):
        for key, holder, template, actor, equivalent, contrast, kind, *anchor in records:
            locator = "/us/usc/t5/s"+key
            sid = "/".join(locator.split("/")[:5])
            parent, = title.findall(f".//{NS}section[@identifier='{sid}']")
            node, = [n for n in parent.iter() if n.get("identifier") == locator]
            content, = node.findall(NS+"content")
            raw = "".join(content.itertext())
            quote, = [s for s in MARK.split(raw.strip()) if holder in s and all(a in s for a in anchor)]
            if (sid in seen or normalized(quote) in quotes or normalized(quote) in corpus
                    or raw.count(quote) != 1 or quote.count(holder) != 1 or not quote.endswith(".")):
                raise ValueError("Source repeat or invalid span " + locator)
            if template.count("{}") != 1 or len({actor, equivalent, contrast}) != 3:
                raise ValueError("Ambiguous template " + locator)
            seen.add(sid)
            quotes.add(normalized(quote))
            start = quote.index(holder)
            i = len(rows)//3
            variants = [(actor, "direct", label), (equivalent, "equivalent", label),
                        (contrast, kind, "unknown")]
            # Vary order independently of polarity. Each group retains the same facts.
            order = ((0,1,2), (1,2,0), (2,0,1), (0,2,1), (1,0,2), (2,1,0))[i % 6]
            for j in order:
                subject, typ, answer = variants[j]
                question = template.format(subject)
                if (normalized(question) in questions or normalized(question) in corpus
                        or len(tok.encode(quote+" "+question+SUFFIX).ids) > 250):
                    raise ValueError("Question repeats or exceeds token limit " + locator)
                questions.add(normalized(question))
                rows.append(dict(id=f"statute7b-{i+1:02}", category="eligibility_"+kind, kind=typ,
                                 passage=quote, question=question, label=answer,
                                 sources=[] if answer == "unknown" else [1], sections=[sid],
                                 holder=holder, holder_start=start, holder_end=start+len(holder),
                                 locator=locator, url=URL))
    if (len({r["sections"][0] for r in rows}) != 18 or
            Counter(r["label"] for r in rows) != dict(permitted=12, required=12, prohibited=12, unknown=18)
            or Counter(r["kind"] for r in rows) != dict(direct=18, equivalent=18, other=6,
                                                         missing=6, excluded=6)):
        raise ValueError("Unexpected group composition")
    return rows


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows = cases(root)
    out = root/"satya07b/law-source/source.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    info = dict(url=URL, sha256=ZIP_SHA, publisher="OLRC", release="119-149", title=5,
                previous_manifests=HISTORY, cases_sha256=fingerprint(rows),
                offsets="Python characters [start,end) in quoted sentence",
                sections=[dict(id=r["id"], locator=r["locator"], quote=r["passage"],
                               holder=r["holder"], holder_start=r["holder_start"],
                               holder_end=r["holder_end"]) for r in rows[::3]])
    out.write_text(json.dumps(info, ensure_ascii=False, indent=2)+"\n")
    print(len(rows), len(info["sections"]), Counter(r["label"] for r in rows))
    print(Counter(r["kind"] for r in rows))
    print("cases", info["cases_sha256"])
    print("source", sha256(out.read_bytes()).hexdigest())
