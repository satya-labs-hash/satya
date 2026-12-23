"""Blinded prohibition and insufficiency pairs drawn from a new US Code title.

The narrow labels ask only what the one printed sentence establishes.
Nothing here represents an inference from a section read in its entirety.
"""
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
NS = "{http://xml.house.gov/schemas/uslm/1.0}"
MARK = re.compile(r'(?<=[.!?])\s+|(?<=[.!?]["”])\s+')
PAIRS = (
    ("403/d/2", "The Whistleblower Protection Coordinato", "actor",
     "How is the Whistleblower Protection Coordinator serving as an advocate for a former employee treated?",
     "How is the employee's union steward serving as an advocate for a former employee treated?"),
    ("405/f/5", "An Office may not provide to Congress o", "missing",
     "The Office has not obtained the whistleblower's consent. What does the provision say about the Office disclosing that whistleblower's identifying information to Congress?",
     "It is unknown whether the Office obtained the whistleblower's consent. What does the provision say about the Office disclosing that whistleblower's identifying information to Congress?"),
    ("408/a", "A member of the Armed Forces, active or", "actor",
     "What is the status of appointing an Armed Forces reservist as Inspector General of the Department of Defense?",
     "What is the status of appointing a civilian with no military membership as Inspector General of the Department of Defense?"),
    ("552/a/6/B/i", "No such notice shall specify a date tha", "exception",
     "Clause (ii) does not apply. How should one classify giving a date in this notice that extends the deadline by eleven working days?",
     "An exception in clause (ii) applies but its terms are not supplied. How should one classify giving a date in this notice that extends the deadline by eleven working days?"),
    ("552a/n", "An individual’s name and address may no", "missing",
     "The sale has no specific statutory authorization or other authorization by law. What follows about an agency selling a person's name and address?",
     "The record does not establish whether the sale is specifically authorized by law. What follows about an agency selling a person's name and address?"),
    ("552b/d/1", "The vote of each agency member particip", "action",
     "What does the sentence establish about allowing proxies for this vote?",
     "What does the sentence establish about publishing the vote on the internet?"),
    ("566/c", "A person designated to represent the ag", "actor",
     "How does the rule treat the designated agency representative on substantive matters chairing the committee?",
     "How does the rule treat an independent outsider who does not represent the agency chairing the committee?"),
    ("580/c", "No action brought to enforce such an aw", "action",
     "An action to enforce the award is before the court. What is the status of dismissal solely because the United States is an indispensable party?",
     "An action to enforce the award is before the court. What is the status of dismissal solely because the plaintiff failed to appear?"),
    ("608/b", "Such rule shall not be repromulgated un", "missing",
     "The agency has not finished its final regulatory flexibility analysis. What is the position on repromulgating this rule now?",
     "It is unclear whether the agency has finished its final regulatory flexibility analysis. What is the position on repromulgating this rule now?"),
    ("1009/e", "An advisory committee shall not conduct", "missing",
     "The designated federal officer or employee is absent. How does this provision treat the advisory committee conducting a meeting?",
     "The designated federal officer's or employee's attendance has not been established. How does this provision treat the advisory committee conducting a meeting?"),
    ("1013/b/3", "An advisory committee required to file ", "action",
     "The advisory committee must file its charter and has yet to do so. What does the passage say about the committee voting on a substantive report today?",
     "The advisory committee must file its charter and has yet to do so. What does the passage say about the committee's employees taking personal leave today?"),
    ("1201", "No member of the Board may hold another", "missing",
     "Neither an exception under law nor a presidential direction applies. What is the status of a Board member holding a second federal position?",
     "Whether an exception under law or a presidential direction applies is unknown. What is the status of a Board member holding a second federal position?"),
    ("3105", "Administrative law judges shall be assi", "action",
     "How are administrative law judges performing duties inconsistent with their judicial responsibilities treated here?",
     "How are administrative law judges submitting claims for travel expenses treated here?"),
    ("3304/c/4/C/iii", "The head of an examining agency may not", "action",
     "What does the text say about the examining agency head delegating authority to submit the clause (i)(II) certification?",
     "What does the text say about the examining agency head delegating authority to schedule interviews?"),
    ("4704", "No contract shall be entered into under", "missing",
     "The appropriation Acts made no advance provision for this contract. How is entering into this contract under the chapter treated?",
     "The contents of the appropriation Acts are not known. How is entering into this contract under the chapter treated?"),
    ("5542/g/4/B", "If a waiver request by a border patrol ", "exception",
     "The border patrol agent's waiver request was denied. What does the sentence establish about ordering the agent to perform the related overtime work?",
     "The border patrol agent's waiver request is still awaiting a decision. What does the sentence establish about ordering the agent to perform the related overtime work?"),
    ("5543/b", "An agency head may not require an emplo", "action",
     "What is the status of the agency head requiring equivalent compensatory time off as compensation for an employee's overtime work?",
     "What is the status of the agency head keeping a record of the employee's overtime work?"),
    ("5567/c", "Recovery may not be made from an indivi", "exception",
     "A person authorized payment under this subchapter outside section 5568 and committed no fraud or crime. How is recovery from this person treated?",
     "A person authorized payment under section 5568 and committed no fraud or crime. How is recovery from this person treated?"),
    ("5724d/b", "No expenses may be paid under this sect", "missing",
     "Government funds paid the expenses under section 5742. What does the provision say about paying those expenses under this section as well?",
     "It is unknown whether government funds already paid the expenses under any authority. What does the provision say about paying those expenses under this section?"),
    ("6329d/b/2", "Leave under paragraph (1) may not be ta", "missing",
     "The employee and the employing agency have reached no agreement on intermittent leave. What follows concerning this employee taking paragraph (1) leave intermittently?",
     "The record does not say whether the employee and the employing agency agreed on intermittent leave. What follows concerning this employee taking paragraph (1) leave intermittently?"),
    ("7117/c/5", "If a hearing is held, it shall not incl", "action",
     "A hearing is being held. What does this text say about including the General Counsel as a party?",
     "A hearing is being held. What does this text say about the General Counsel attending as a spectator?"),
    ("7515/b/3", "If the head of an agency is responsible", "action",
     "The agency head is responsible for determining whether the supervisor committed the paragraph (1) personnel violation. What is the status of the agency head delegating this determination?",
     "The agency head is responsible for determining whether the supervisor committed the paragraph (1) personnel violation. What is the status of the agency head delegating the scheduling of interviews?"),
    ("8132", "No court, insurer, attorney, or other p", "missing",
     "The United States' interest is neither satisfied nor assured of satisfaction. What follows for an insurer distributing these settlement proceeds to the beneficiary?",
     "The record is silent on satisfaction or assurance of the United States' interest. What follows for an insurer distributing these settlement proceeds to the beneficiary?"),
    ("9003/b/2", "The premiums shall not be adjusted duri", "missing",
     "The Office and the carrier have not agreed to a change. What is the status of adjusting premiums during the contract term?",
     "The parties' agreement or disagreement is not known. What is the status of adjusting premiums during the contract term?"),
)


def cases(root):
    root = Path(root)
    source = root / "satya05/extra-source" / URL.rsplit("/", 1)[-1]
    if sha256(source.read_bytes()).hexdigest() != ZIP_SHA:
        raise ValueError("Expected the archived OLRC release")
    with ZipFile(source) as z:
        tree = ET.fromstring(z.read("usc05.xml"))
    if (tree.get("identifier") != "/us/usc/t5" or
            tree.findtext(NS+"meta/"+NS+"docPublicationName") != "Online@119-149" or
            tree.findtext(NS+"meta/{http://purl.org/dc/elements/1.1/}publisher") != "OLRC"):
        raise ValueError("Unexpected publisher, title or release")
    bank = root/"satya0-v1/data"
    previous = "\n".join(" ".join(r["text"].split()).casefold()
                         for split in ("train","valid","test")
                         for r in map(json.loads,(bank/(split+".jsonl")).read_text().splitlines()))
    tok = Tokenizer.from_file(str(bank/"tokenizer.json"))
    result = []
    used = set()
    for i,(key, prefix, kind, positive, foil) in enumerate(PAIRS):
        loc = "/us/usc/t5/s" + key
        sec = loc.split("/",5)
        section = "/".join(sec[:5])
        node, = tree.findall(f".//*[@identifier='{loc}']")
        content, = node.findall(NS+"content")
        raw = "".join(content.itertext())
        sentence, = [s for s in MARK.split(raw) if s.startswith(prefix)]
        if (not sentence.endswith(".") or raw.count(sentence)!=1 or section in used
                or " ".join(sentence.split()).casefold() in previous):
            raise ValueError("Incomplete sentence, repeat or overlap in " + loc)
        used.add(section)
        for question, label in [(positive,"prohibited"), (foil,"unknown")][::1 if i%2 else -1]:
            if len(tok.encode(sentence + " " + question).ids)>242:
                raise ValueError("Too long " + loc)
            result.append(dict(id=f"title5-{i+1:02}",category="outside_"+kind,
                               passage=sentence,question=question,label=label,
                               sources=[] if label=="unknown" else [1],
                               sections=[section],locator=loc,url=URL))
    return result


if __name__=="__main__":
    root=Path(sys.argv[1])
    rows=cases(root)
    out=root/"satya05/extra-source/source.json"
    info=dict(url=URL, sha256=ZIP_SHA, publisher="OLRC", release="119-149", title=5,
              sections=[dict(locator=r["locator"],quote=r["passage"]) for r in rows[::2]])
    out.write_text(json.dumps(info,ensure_ascii=False,indent=2)+"\n")
    print(len(rows),len(info["sections"]),Counter(r["label"] for r in rows))
    print(Counter(r["category"] for r in rows))
