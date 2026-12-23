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
from .relative06 import FROZEN, MARK, NS, URL, ZIP_SHA, fingerprint, normalized


HISTORY = {**FROZEN, "satya06c/relative-source":
           "bff59cd8ad6aa71425287836d52e201553e2a46195ab5df76153444196cb57d4"}

# XML locator, literal holder, fixed predicate and context, two expressions
# for one role, contrast, reason for the contrast, optional sentence anchor.
REQUIRED = (
    ("504/h", "The head of each agency",
     "What does this provision say about {} promptly providing the Chairman of the Administrative Conference of the United States with all the information the Chairman requests to comply with subsections (e), (f), and (g)?",
     "the head of the agency", "the official who heads that agency",
     "a records contractor working for the agency head", "other"),
    ("612/c", "A court of the United States",
     "In an action of the specified kind and for the purposes of subsection (b), what is the status of {} granting the Small Business Administration Chief Counsel for Advocacy's application to appear?",
     "a court of the United States", "a United States federal court",
     "a state court outside the federal court system", "excluded"),
    ("3132/d", "Any agency or unit which is excluded from coverage under subsection (c) of this section",
     "How does the passage treat {} making a sustained effort to align its personnel system with the Senior Executive Service as far as practicable?",
     "a unit excluded from coverage under subsection (c)",
     "a unit that subsection (c) leaves outside the scope of coverage",
     "a unit whose coverage status under subsection (c) has not been established", "missing"),
    ("3318/c/1", "The Director or the head of the agency",
     "What does this text establish about {} determining whether the appointing authority's reasons are sufficient, taking into account any response from the preference eligible under paragraph (2)?",
     "the head of the agency", "the agency's top official who runs it",
     "the preference eligible who submitted a response", "other", "shall determine the sufficiency"),
    ("5383/a", "Each appointing authority",
     "Under the Office of Personnel Management's criteria, what is the rule for {} determining which section 5382 rate each senior executive under that authority will receive?",
     "the appointing authority", "the authority empowered to make the appointments",
     "a payroll clerk carrying out the appointing authority's decisions", "other"),
    ("6505/a", "The head of each executive agency",
     "What does this rule say about {} designating one of that agency's employees as Telework Managing Officer?",
     "the head of the executive agency", "the person at the head of that executive agency",
     "the prospective Telework Managing Officer acting on their own behalf", "other"),
    ("7111/e", "A labor organization seeking exclusive recognition",
     "What is the status of {} submitting its list of officers and representatives, constitution, bylaws and statement of objectives to the Authority and the agency concerned?",
     "a labor organization seeking exclusive recognition",
     "a union applying to be recognized as the exclusive representative",
     "a labor organization seeking no exclusive recognition", "excluded"),
    ("8147/b", "An agency or instrumentality not dependent on an annual appropriation",
     "How does the provision treat {} making the required deposit from funds it controls in the first fifteen days of October after the statement is furnished?",
     "an agency not dependent on an annual appropriation",
     "an agency that does not rely on yearly appropriations",
     "an agency that depends on an annual appropriation", "excluded"),
    ("8506/b", "The agency administering the unemployment compensation law of a State",
     "What does this sentence say about {} furnishing the Secretary with the information the Secretary considers necessary to carry out the subchapter?",
     "the agency administering a State's unemployment compensation law",
     "the state agency responsible for administering its unemployment benefits statute",
     "a state agency whose duties are unspecified", "missing"),
    ("8709/b", "A company issuing a policy under subsection (a) of this section",
     "What does the sentence establish about {} establishing an administrative office under a name approved by the Office?",
     "a company issuing a policy under subsection (a)",
     "the insurer that issues the subsection (a) policy",
     "a company issuing an insurance policy under unspecified authority", "missing"),
    ("8958/e", "Each participating qualified company",
     "How is {} maintaining accounting records containing the information and reports required by the Office treated?",
     "a participating qualified company", "a qualified company taking part in the program",
     "a qualified company whose participation is unknown", "missing"),
)

PERMITTED = (
    ("303/b", "An employee of the Department of Defense lawfully assigned to investigative duties",
     "What does this provision establish about {} administering oaths to witnesses in an official investigation?",
     "a Department of Defense employee lawfully assigned to investigative duties",
     "a Defense Department employee legally tasked with conducting investigations",
     "a Defense Department employee with no investigative assignment", "excluded"),
    ("500/b", "An individual who is a member in good standing of the bar of the highest court of a State",
     "The required written declaration of current qualification and authority to act for the client has been filed with the agency. How does this provision treat {} representing the client before that agency?",
     "a member in good standing of the bar of a State's highest court",
     "a lawyer in good standing with the bar of the State's court of last resort",
     "a lawyer whose standing with the bar of the State's highest court is unverified", "missing"),
    ("1221/c/1", "Any employee, former employee, or applicant for employment seeking corrective action under subsection (a)",
     "What is the rule for {} requesting that the Board order a stay of the personnel action involved?",
     "an applicant for employment seeking corrective action under subsection (a)",
     "a job applicant pursuing the remedy provided by subsection (a)",
     "a job applicant who is not seeking corrective action under subsection (a)", "excluded"),
    ("1306", "The Director of the Office of Personnel Management and authorized representatives of the Director",
     "What does this text say about {} administering oaths to witnesses in a matter pending before the Office of Personnel Management?",
     "an authorized representative of the Director of the Office of Personnel Management",
     "someone the Office of Personnel Management's Director has authorized to act as the Director's representative",
     "an assistant to the Director who lacks authorization to represent the Director", "excluded"),
    ("3151/c", "The President",
     "The Attorney General made the recommendations. What is the status of {} awarding ranks to members of the FBI–DEA Senior Executive Service on those recommendations in accordance with section 4507?",
     "the President", "the person holding the office of President",
     "the Attorney General who made the recommendations", "other"),
    ("3344", "An agency as defined by section 551 of this title which occasionally or temporarily is insufficiently staffed with administrative law judges appointed under section 3105 of this title",
     "How does the sentence treat {} using administrative law judges selected by the Office of Personnel Management from other agencies with their consent?",
     "a section 551 agency temporarily short of administrative law judges appointed under section 3105",
     "an agency within the definition in section 551 that has a temporary shortage of section 3105 administrative law judges",
     "a section 551 agency whose staffing level for section 3105 judges is unstated", "missing"),
    ("3352/b", "An employee who meets the conditions described under subsection (a)(1), (2), and (3)",
     "What does this say about {} voluntarily applying to transfer to a position described in subsection (a) within another Executive agency?",
     "an employee who meets the conditions in subsection (a)(1), (2), and (3)",
     "a staff member satisfying all three conditions listed in subsection (a)(1) through (3)",
     "an employee known to meet conditions (a)(1) and (2) whose status under (a)(3) is unclear", "missing"),
    ("8706/d/1", "An individual making an election under this subsection",
     "How does the text treat {} canceling that election at any time?",
     "the individual making an election under this subsection",
     "the person who made the choice provided for in this subsection",
     "a beneficiary of the person who made that election", "other"),
    ("8906/e/1/A", "An employee enrolled in a health benefits plan under this chapter who is placed in a leave without pay status",
     "Under the Office's regulations, what is the status of {} having personal and family coverage continued under the plan for six months?",
     "an employee enrolled in this chapter's health benefits plan and placed on leave without pay",
     "a worker already enrolled in a health plan under the chapter who has been put on unpaid leave",
     "an employee enrolled in the plan who remains at work on full pay and has not been placed on leave", "excluded"),
    ("10204/b", "The Director of the United States Secret Service or the designee of the Director",
     "What does this provision say about {} appointing a candidate above the minimum rate of basic pay for the Officer rank because of the candidate's superior qualifications?",
     "the designee of the Director of the United States Secret Service",
     "the person designated by the United States Secret Service Director",
     "an outside recruiter advising the Director's designee", "other"),
    ("8714d/d/4/A", "An individual making an election under this section",
     "The allowable amount exceeds $2,000. How does the sentence treat {} designating only $2,000 of the total allowable amount for payment pursuant to the election?",
     "an individual making an election under this section",
     "the person exercising the choice that this section provides",
     "an individual whose election under this section is unconfirmed", "missing"),
)

PROHIBITED = (
    ("1212/c/2", "The Special Counsel",
     "An individual brought an appeal under section 7701 and withheld consent. What is the status of {} intervening in that appeal without the individual's consent?",
     "the Special Counsel", "the official holding the position of Special Counsel",
     "a private lawyer advising the Special Counsel", "other"),
    ("3110/b", "A public official",
     "What does the sentence say about {} appointing a relative to a civilian position in the hiring agency?",
     "a public official serving in that agency",
     "a person who holds public office in the agency in question",
     "a public official serving elsewhere with no jurisdiction or control over the hiring agency", "excluded"),
    ("3395/c", "A limited term appointee or a limited emergency appointee",
     "How does the text treat {} continuing to hold a position under a limited term appointment?",
     "a limited term appointee with 37 months of aggregate service under limited term appointments in the preceding 48 months",
     "a person appointed for a limited term who has spent a total of 37 of the last 48 months in such appointments",
     "a limited term appointee whose total service during the preceding 48 months is unspecified", "missing"),
    ("5535/a", "An officer",
     "What does this provision establish about {} receiving pay in addition to regular office pay for performing the duties of a vacant office as authorized by sections 3345–3347?",
     "an officer", "the holder of the regular office acting as an officer",
     "a person whose status as an officer is not established", "missing"),
    ("5707a/c", "The Administrator of General Services",
     "What is the rule for {} including an unapproved hotel in a directory of lodging accommodations?",
     "the Administrator of General Services", "the official serving as General Services Administrator",
     "the owner of a privately published lodging directory", "other"),
    ("6130/b", "An agency",
     "What is the status of {} participating in a flexible schedule program under that agreement?",
     "an agency whose collective bargaining agreement contains premium pay provisions inconsistent with applicable section 6123",
     "an agency covered by a collective bargaining agreement whose premium pay terms conflict with the applicable rules of section 6123",
     "an agency whose collective bargaining agreement fully complies with sections 6123 and 6128 on premium pay", "excluded"),
    ("6338/a", "An employee",
     "How does the text treat {} threatening another employee to interfere with that employee's right to contribute annual leave under this subchapter?",
     "an employee", "a staff member employed by the agency",
     "an outside vendor acting solely as an independent contractor", "other"),
    ("8412a/b/5", "A retirement-eligible employee who makes an election under this subsection",
     "What does this sentence say about {} making an election under section 8420a?",
     "a retirement-eligible employee who makes an election under this subsection",
     "an employee eligible to retire who has exercised the option in this subsection",
     "an employee eligible to retire who has made no election under this subsection", "excluded"),
    ("8433/d/2", "A former employee or Member",
     "What is the status of {} returning a payment made pursuant to an election under this section?",
     "a former employee", "a person formerly employed by the agency who has since left its employment",
     "a payee whose employment and membership history are both unknown", "missing"),
    ("9101/e/3", "The criminal justice agency providing the criminal history record information through such systems",
     "What does the sentence establish about {} limiting disclosure solely because the repository was accessed from outside the State?",
     "the criminal justice agency providing the criminal history record information through the systems",
     "the criminal justice agency that supplies those criminal record details through the systems",
     "an independent software vendor that built the supplying agency's systems", "other"),
    ("9813/f", "A limited term appointee",
     "What does this rule say about {} serving eight consecutive years under a combination of limited appointments?",
     "a limited term appointee", "a person holding a limited term appointment",
     "a limited emergency appointee who holds no limited term appointment", "excluded"),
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
    if len(seen) != 138 or len(quotes) != 138:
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
                rows.append(dict(id=f"statute7-{i+1:02}", category="eligibility_"+kind, kind=typ,
                                 passage=quote, question=question, label=answer,
                                 sources=[] if answer == "unknown" else [1], sections=[sid],
                                 holder=holder, holder_start=start, holder_end=start+len(holder),
                                 locator=locator, url=URL))
    if (len({r["sections"][0] for r in rows}) != 33 or
            Counter(r["label"] for r in rows) != dict(permitted=22, required=22, prohibited=22, unknown=33)
            or Counter(r["kind"] for r in rows) != dict(direct=33, equivalent=33, other=11,
                                                         missing=11, excluded=11)):
        raise ValueError("Unexpected group composition")
    return rows


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows = cases(root)
    out = root/"satya07/law-source/source.json"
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
