"""Frozen pairs comparing covered and unaddressed acts in unseen Title 5 sections."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from tokenizers import Tokenizer

URL = "https://uscode.house.gov/download/releasepoints/us/pl/119/149/xml_usc05@119-149.zip"
ZIP_SHA = "3e742d0400b7f80429955a804face5bfb03ff1c01b66d6c89a5aef4e29ebeeea"
FIRST_SHA = "a1831119a437dacdf5e88be777a8bf030b24b7240e545b64160a3928be8e1581"
NS = "{http://xml.house.gov/schemas/uslm/1.0}"
MARK = re.compile(r'(?<=[.!?])\s+|(?<=[.!?]["”])\s+')

# One substitution only within each question pair. Neither source nor facts change.
# Both the label and subsection locator are private evaluation metadata.
PAIRS = (
    ("13103/g/2/B", "The Office of Government Ethics,", "permitted", "actor",
     "After consulting the Secretary of Defense, what is the status of {} prescribing procedures under this paragraph?",
     "the Office of Government Ethics", "the Department of Labor"),
    ("1014/c", "The Administrator of General Services may", "permitted", "action",
     "How does the text treat the Administrator of General Services {}?",
     "issuing regulations to implement this section", "filing a lawsuit to enforce this section"),
    ("1213/e/1", "The complainant may submit comments", "permitted", "actor",
     "What does the passage establish about {} submitting comments on the agency report to the Special Counsel ten days after receiving a copy?",
     "the complainant", "an observer who is not the complainant"),
    ("610/a", "Such plan may be amended", "permitted", "action",
     "The agency intends to publish its decision in the Federal Register. How is the agency {} treated?",
     "amending the plan by publishing the revision there", "transferring the plan to another agency by publishing the decision there"),
    ("1214/b/2/B", "The Special Counsel may include", "permitted", "action",
     "What does this rule say about the Special Counsel {}?",
     "including recommendations for corrective action in the report", "ordering the agency to implement corrective action"),
    ("13102/b", "The Judicial Conference may delegate", "permitted", "actor",
     "How does the provision classify the Judicial Conference delegating its authority under this subchapter to {}?",
     "an ethics committee it established", "a private firm that is not an ethics committee"),
    ("7118/a/6", "After such a hearing the Authority", "permitted", "action",
     "The hearing has concluded and notice was given. What follows about the Authority {}?",
     "receiving further evidence", "refunding the filing fee"),
    ("8714b/b/2", "An employee may reduce or stop", "permitted", "action",
     "How does the sentence address an employee {} the coverage elected under this section?",
     "reducing", "transferring to another employee"),
    ("3308", "The Office shall make the reasons", "required", "action",
     "What does the rule say about the Office {} the reasons for its decision under this section?",
     "placing in its public records", "mailing each applicant a copy of"),
    ("5347/e", "Conclusions and recommendations", "required", "action",
     "What follows for the Committee {} by majority vote?",
     "formulating recommendations", "appointing a treasurer"),
    ("7701/b/1", "A copy of the decision shall", "required", "actor",
     "How is furnishing a copy of the decision to {} treated?",
     "the Office of Personnel Management", "a newspaper that is not a party to the appeal"),
    ("3111a/a", "The head of each agency operating", "required", "action",
     "An agency operates an internship program. How is its head appointing someone from within the agency to be {} classified?",
     "the internship coordinator", "an independent safety auditor"),
    ("3706/d", "On request of the Office,", "required", "actor",
     "The Office requested the reports necessary to carry out the section. How does the provision treat {} providing those reports to the Office?",
     "the agencies", "independent private publishers"),
    ("1007/a", "Each agency shall maintain systematic", "required", "action",
     "What is the status of an agency {} systematic information about the nature, functions and operations of its advisory committees?",
     "maintaining", "selling public access to"),
    ("563/b/2", "The report and any recommendations", "required", "action",
     "A member of the public has requested the convener's report. How is {} the report treated?",
     "providing public access to", "commissioning an independent audit of"),
    ("8425/d", "The Marshal shall notify", "required", "actor",
     "What does the paragraph say about {} notifying the member in writing of the separation date at least 60 days in advance?",
     "the Marshal", "the member's bank"),
    ("406/f/6", "A determination by the Attorney General", "prohibited", "actor",
     "What does this language establish about {} reviewing the Attorney General's determination under paragraph (2)?",
     "a court", "an internal administrative committee outside the courts"),
    ("1204/h", "The Board shall not issue advisory", "prohibited", "action",
     "How does the text treat the Board {} advisory opinions?",
     "issuing", "archiving previously published"),
    ("2902/a", "The seal of the United States may not", "prohibited", "action",
     "The President has not yet signed the commission. What does the passage establish about {}?",
     "affixing the seal of the United States to the commission", "making a paper copy of the commission"),
    ("3172/a", "The advisory board may not", "prohibited", "actor",
     "How is {} taking part in the selection process under section 3171(f) treated?",
     "the advisory board", "a consultant independent of the advisory board"),
    ("4513", "During any fiscal year, the President", "prohibited", "action",
     "The President has already made 50 awards under this section this fiscal year. How is the President {} in the same fiscal year treated?",
     "making one additional award under the section", "nominating someone for an award under the section"),
    ("5550/e", "Travel time to and from home", "prohibited", "actor",
     "What does the provision say about counting the time {} spends traveling from home to the duty station as working hours?",
     "a border patrol agent", "a postal worker"),
    ("8345/k/4", "The Office may not accept pay", "prohibited", "actor",
     "How is the Office accepting payment from {} for withholding State income taxes from annuities treated?",
     "a State", "a private individual"),
    ("13109/a/2", "Any information required to be provided", "prohibited", "action",
     "The information was required from an individual by this subsection. What follows about {}?",
     "disclosing this information to the public", "verifying the accuracy of this information internally"),
)


def cases(root):
    root = Path(root)
    paths = root / "satya05/extra-source"
    source = paths / URL.rsplit("/", 1)[-1]
    first = (paths / "source.json").read_bytes()
    if sha256(source.read_bytes()).hexdigest() != ZIP_SHA or sha256(first).hexdigest() != FIRST_SHA:
        raise ValueError("Original Title 5 inputs changed")
    with ZipFile(source) as z:
        tree = ET.fromstring(z.read("usc05.xml"))
    if (tree.get("identifier") != "/us/usc/t5" or
            tree.findtext(NS+"meta/"+NS+"docPublicationName") != "Online@119-149" or
            tree.findtext(NS+"meta/{http://purl.org/dc/elements/1.1/}publisher") != "OLRC"):
        raise ValueError("Unexpected publisher, title or release")
    bank = root/"satya0-v1/data"
    prior = json.loads(first)["sections"]
    previous = "\n".join(" ".join(r["text"].split()).casefold()
                         for split in ("train","valid","test")
                         for r in map(json.loads,(bank/(split+".jsonl")).read_text().splitlines()))
    previous += "\n" + "\n".join(" ".join(r["quote"].split()).casefold() for r in prior)
    tok = Tokenizer.from_file(str(bank/"tokenizer.json"))
    result = []
    used = {"/".join(r["locator"].split("/")[:5]) for r in prior}
    if len(used)!=24:
        raise ValueError("First Title 5 audit no longer has 24 distinct sections")
    for i,(key, prefix, gold, kind, phrase, stated, other) in enumerate(PAIRS):
        loc = "/us/usc/t5/s" + key
        section = "/".join(loc.split("/")[:5])
        parent, = tree.findall(f".//{NS}section[@identifier='{section}']")
        node, = [n for n in parent.iter() if n.get("identifier")==loc]
        content, = node.findall(NS+"content")
        raw = "".join(content.itertext())
        sentence, = [s for s in MARK.split(raw) if s.startswith(prefix)]
        if (not sentence.endswith(".") or raw.count(sentence)!=1 or section in used
                or " ".join(sentence.split()).casefold() in previous):
            raise ValueError("Incomplete sentence, repeat or overlap in " + loc)
        used.add(section)
        for value, label in [(stated,gold), (other,"unknown")][::1 if i%2 else -1]:
            question = phrase.format(value)
            if len(tok.encode(sentence + " " + question).ids)>242:
                raise ValueError("Too long " + loc)
            result.append(dict(id=f"balanced5-{i+1:02}",category="balanced_"+kind,
                               passage=sentence,question=question,label=label,
                               sources=[] if label=="unknown" else [1],
                               sections=[section],locator=loc,url=URL))
    if len(used)!=48 or Counter(r["label"] for r in result)!=dict(permitted=8,required=8,prohibited=8,unknown=24):
        raise ValueError("Unbalanced evaluation")
    return result


if __name__=="__main__":
    root=Path(sys.argv[1])
    rows=cases(root)
    out=root/"satya05/balanced-source/source.json"
    out.parent.mkdir(exist_ok=True,parents=True)
    info=dict(url=URL, sha256=ZIP_SHA, publisher="OLRC", release="119-149", title=5,
              previous_quote_manifest=FIRST_SHA,
              sections=[dict(locator=r["locator"],quote=r["passage"]) for r in rows[::2]])
    out.write_text(json.dumps(info,ensure_ascii=False,indent=2)+"\n")
    print(len(rows),len(info["sections"]),Counter(r["label"] for r in rows))
    print(Counter(r["category"] for r in rows))
