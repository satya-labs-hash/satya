"""Frozen stress test for distinguishing a modified subject from related parties.

Each sentence is quoted from Title 5. A question pair differs only in the named
actor. The source alone establishes one answer and leaves its contrast unknown.
Exact holder offsets are character-based [start, end), excluding syntactic
commas separating the subject and predicate. They are for evaluation only.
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
from .freshlaw06 import MARK, NS, PREVIOUS, URL, ZIP_SHA, fingerprint, normalized

FROZEN = {**PREVIOUS, "satya06b/freshlaw-source":
          "1714527f161b2ed301c8fdd027a0745f446ee80f758751c406d0d4c7910436fd"}

# The holder field also uniquely selects its sentence within the XML content.
# Context and action are fixed within each pair, including all exceptions.
REQUIRED = (
    ("1506/b", "the Federal agency to which the order is certified", "recipient",
     "The order has become final. What does the passage say about {} withholding the amount specified in the order on its terms?",
     "the Federal agency that received certification of the order",
     "a Federal agency to which the order was never certified"),
    ("3115/d/1", "The head of an agency making an appointment under subsection (b)", "nested_role",
     "For an appointment under subsection (b), how does this sentence treat {} publicly advertising the positions under this section?",
     "the head of the agency making the appointment",
     "the recruiting officer working for the head of that agency"),
    ("5514/a/1", "All Federal agencies to which debts are owed and which have outstanding delinquent debts", "qualification",
     "What is the rule for {} participating at least annually in computer matching of delinquent debt records against Federal employee records to identify employees in arrears?",
     "a Federal agency owed debts that are past due",
     "a private lender owed debts that are past due"),
    ("6364/a/1", "Each agency that establishes a leave bank", "consultation",
     "How does this treat {} setting up a three-member board to administer the leave bank, with labor representation and the specified consultation?",
     "the agency that set up the leave bank",
     "the labor organization represented on the board"),
    ("8702/b", "An employee desiring not to be insured", "qualification",
     "What does the sentence establish about {} giving the employing office written notice on the prescribed form?",
     "an employee who wants to decline the insurance",
     "an employee who wants to keep the insurance"),
    ("9004/e", "Each carrier participating under this chapter", "qualification",
     "What is the rule for {} keeping records that separately account for all funds received under this chapter, including investment earnings?",
     "an insurance carrier participating under the chapter",
     "a bank handling deposits for a participating carrier"),
    ("13105/e", "Each individual identified in section 13103(c) of this title who is a candidate for nomination or election to the Office of President or Vice President", "nested_role",
     "What does this say about {} filing the reports required by this subchapter with the Federal Election Commission?",
     "a person listed in section 13103(c) seeking nomination for Vice President",
     "the campaign treasurer of a person listed in section 13103(c) seeking nomination for Vice President"),
)
PERMITTED = (
    ("1215/a/4", "An employee subject to a final order imposing disciplinary action under this subsection", "standing",
     "The petition is filed with the court and within the time specified by section 7703(b). How does this treat {} obtaining judicial review of the disciplinary order?",
     "the employee disciplined by a final order under this subsection",
     "a colleague who is not subject to the disciplinary order"),
    ("2303/d/1", "An employee of the Federal Bureau of Investigation who makes an allegation of a reprisal under regulations promulgated under this section", "standing",
     "How does the passage treat {} appealing the Bureau's final determination under those regulations to the Merit Systems Protection Board under section 1221?",
     "the FBI employee who alleged retaliation under the specified regulations",
     "the FBI employee accused of retaliation who made no such allegation"),
    ("3330a/a/1/A", "A preference eligible who alleges that an agency has violated such individual’s rights under any statute or regulation relating to veterans’ preference", "standing",
     "What is the status of {} filing a complaint with the Secretary of Labor?",
     "a preference eligible alleging that an agency violated her statutory veterans' preference rights",
     "a witness to the alleged violation who claims no interference with her own rights"),
    ("8417/b/1", "An employee or Member who has a former spouse", "beneficiary",
     "Under the Office's procedures, how is {} electing a section 8419(a) reduction in the employee's annuity to fund a section 8445 survivor annuity for the former spouse treated?",
     "the employee whose marriage ended", "that employee's former spouse"),
    ("8440c/a/1", "A judge of the United States Court of Federal Claims who is covered by section 178 of title 28", "qualification",
     "What does the sentence establish about {} choosing to contribute part of their basic pay to the Thrift Savings Fund?",
     "a Court of Federal Claims judge covered by section 178 of title 28",
     "a Court of Federal Claims judge outside the coverage of section 178 of title 28"),
    ("8465/a", "An individual entitled to an annuity payable from the Fund", "beneficiary",
     "How does this provision treat {} declining part of the Fund annuity by signing a waiver and filing it with the Office?",
     "the person entitled to that annuity", "a relative with no entitlement to that annuity"),
    ("13104/f/6/C/i", "The court in which such action is brought", "venue",
     "What does this sentence say about {} assessing a civil penalty of $8,000 against the individual?",
     "the court where the action was filed", "a different court where the action was never filed"),
)
PROHIBITED = (
    ("501", "An individual, firm, or corporation practicing before an agency of the United States", "qualification",
     "What does this text establish about {} using a Senator's name in advertising the business?",
     "a firm practicing before a United States agency",
     "a firm with no practice before any United States agency"),
    ("2904", "An employee of an Executive agency who is authorized to administer the oath of office required by section 3331 of this title, or any other oath required by law in connection with employment in the executive branch", "authority",
     "What does this say about {} charging a fee for administering the section 3331 oath of office?",
     "an Executive agency employee authorized to administer the oath",
     "an independent notary who is not an Executive agency employee"),
    ("3303", "An individual concerned in examining an applicant for or appointing him in the competitive service", "authority",
     "A Senator's recommendation concerns qualifications alone, not character or residence. What is the status of {} considering it?",
     "the person examining the applicant for a competitive service position",
     "an adviser with no part in examining or appointing the applicant"),
    ("3502/f/3", "An employee with critical knowledge and skills (as defined by the Secretary concerned)", "qualification",
     "The Secretary determines participation would impair the Defense Department's mission. What is the rule for {} participating in a voluntary separation under paragraph (1)(A)?",
     "an employee whose knowledge and skills qualify as critical under the Secretary's definition",
     "an employee whose knowledge and skills fall outside the Secretary's definition of critical"),
    ("5536", "An employee or a member of a uniformed service whose pay or allowance is fixed by statute or regulation", "qualification",
     "There is no specific legal authorization for additional pay. How does this treat {} receiving extra pay for disbursing public money?",
     "a uniformed service member whose pay and allowance are fixed by regulation",
     "a uniformed service member whose pay and allowance are fixed by neither statute nor regulation"),
    ("5537/b", "An official of a court of the United States or the District of Columbia", "venue",
     "What does the sentence establish about {} receiving witness fees for attendance before a court where that official is officiating?",
     "an official of a United States federal court", "an official of a state court outside the District of Columbia"),
    ("7323/b/1", "An employee of the Federal Election Commission (except one appointed by the President, by and with the advice and consent of the Senate)", "exception",
     "What is the status of {} asking a Member of Congress for a political contribution?",
     "a Federal Election Commission employee who was not appointed by the President",
     "a Federal Election Commission employee appointed by the President with the Senate's advice and consent"),
)


def cases(root):
    root = Path(root)
    archive = root / "satya05/extra-source" / URL.rsplit("/", 1)[-1]
    if sha256(archive.read_bytes()).hexdigest() != ZIP_SHA:
        raise ValueError("Source archive changed")
    with ZipFile(archive) as z:
        title = ET.fromstring(z.read("usc05.xml"))
    if title.get("identifier") != "/us/usc/t5":
        raise ValueError("Not Title 5")

    seen, excerpts = set(), set()
    for folder, expected in FROZEN.items():
        data = (root / folder / "source.json").read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError("Earlier holdout changed")
        for item in json.loads(data)["sections"]:
            seen.add("/".join(item["locator"].split("/")[:5]))
            excerpts.add(normalized(item["quote"]))
    if len(seen) != 117 or len(excerpts) != 117:
        raise ValueError("Unexpected historical coverage")
    bank = root/"satya0-v1/data"
    corpus = "\n".join(normalized(json.loads(line)["text"])
                       for split in ("train", "valid", "test")
                       for line in (bank/(split+".jsonl")).read_text().splitlines())
    tok = Tokenizer.from_file(str(bank/"tokenizer.json"))
    rows, questions = [], set()
    for label, items in (("required", REQUIRED), ("permitted", PERMITTED), ("prohibited", PROHIBITED)):
        for key, holder, contrast, template, actor, other in items:
            locator = "/us/usc/t5/s" + key
            sid = "/".join(locator.split("/")[:5])
            parent, = title.findall(f".//{NS}section[@identifier='{sid}']")
            node, = [n for n in parent.iter() if n.get("identifier") == locator]
            content, = node.findall(NS+"content")
            raw = "".join(content.itertext())
            quote, = [s for s in MARK.split(raw.strip()) if holder in s]
            if (sid in seen or normalized(quote) in excerpts or normalized(quote) in corpus
                    or raw.count(quote) != 1 or quote.count(holder) != 1 or not quote.endswith(".")):
                raise ValueError("Source repeat or invalid span " + locator)
            if template.count("{}") != 1 or actor == other:
                raise ValueError("Invalid pair " + locator)
            seen.add(sid)
            excerpts.add(normalized(quote))
            start = quote.index(holder)
            i = len(rows)//2
            alternatives = [(actor, label), (other, "unknown")]
            for name, answer in alternatives[::1 if i % 2 else -1]:
                question = template.format(name)
                if (normalized(question) in questions or normalized(question) in corpus
                        or len(tok.encode(quote+" "+question+SUFFIX).ids) > 250):
                    raise ValueError("Duplicate or overlong question " + locator)
                questions.add(normalized(question))
                rows.append(dict(id=f"relative6-{i+1:02}", category="holder_"+contrast,
                                 passage=quote, question=question, label=answer,
                                 sources=[] if answer == "unknown" else [1], sections=[sid],
                                 holder=holder, holder_start=start, holder_end=start+len(holder),
                                 locator=locator, url=URL))
    if (len(seen) != 138 or len(questions) != 42 or
            Counter(r["label"] for r in rows) != dict(permitted=7, required=7, prohibited=7, unknown=21)):
        raise ValueError("Unexpected counts")
    return rows


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows = cases(root)
    out = root / "satya06c/relative-source/source.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    info = dict(url=URL, sha256=ZIP_SHA, publisher="OLRC", release="119-149", title=5,
                previous_manifests=FROZEN, cases_sha256=fingerprint(rows),
                offsets="Python characters [start,end) in quote",
                sections=[dict(id=r["id"], locator=r["locator"], quote=r["passage"],
                               holder=r["holder"], holder_start=r["holder_start"],
                               holder_end=r["holder_end"]) for r in rows[::2]])
    out.write_text(json.dumps(info, ensure_ascii=False, indent=2)+"\n")
    print(len(rows), len(info["sections"]), Counter(r["label"] for r in rows))
    print(Counter(r["category"] for r in rows))
    print("cases", info["cases_sha256"])
    print("source", sha256(out.read_bytes()).hexdigest())
