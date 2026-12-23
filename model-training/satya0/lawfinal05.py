"""Second 0.5 holdout. Project reading labels only, without external legal claims.

These are questions about the language of the supplied sentences taken alone,
not statements of current law. A restriction concerns the precise treatment
excluded by the text. In particular, denial of a defense or immunity concerns
recognizing it, not merely asking for it. For admissibility clauses the question
is about a party's use of evidence, not a duty of the fact finder to rely on it.
For definitional clauses the issue is a prescribed legal classification, not
other actions a person so classified might take.
"""
from collections import Counter
import json
from pathlib import Path

from tokenizers import Tokenizer

from cases01 import SUFFIX, LABELS
from route04 import MARK
from statutes04 import cases as earlier_cases
from holdlaw05 import cases as first_cases, _extract


# Unique sentence prefixes, followed by independently written questions.
# No scores, cached model responses or training inputs enter the prompts.
_BLOCKS = (
    (
        ("t15/s719o", "All Federal officers and agencies", (
            ("prohibited", "A permit was issued under this chapter. How does the passage treat excluding a person from participation in an activity under the permit because of national origin?"),
            ("required", "What is the status of Federal agencies taking the affirmative action necessary to prevent exclusion based on race from activities under permits issued under this chapter?"),
            ("unknown", "A permit was issued under this chapter. What does the excerpt establish about a Federal agency publishing a list of everyone who participated in an activity under the permit?"),
        )),
    ),
    (
        ("t11/s103", "Subchapter III of chapter 7", (
            ("unknown", "A case is under chapter 7. The record does not say whether it concerns a stockbroker. What follows about applying subchapter III of chapter 7?"),
            ("prohibited", "A case is under chapter 7. The parties agree the case does not concern a stockbroker. What follows about applying subchapter III of chapter 7?"),
        )),
    ),
    (
        ("t17/s1205", "Nothing in this chapter abrogates", (
            ("prohibited", "The State statute protects personal privacy in Internet use. How is treating this chapter as supplying a defense to a civil action under that statute classified?"),
            ("unknown", "The State statute regulates water quality alone. How is treating this chapter as supplying a defense to a civil action under that statute classified?"),
        )),
        ("t35/s296", "Any State, any instrumentality", (
            ("unknown", "A State employee acted in a purely personal capacity. According to the passage alone, what is the status of recognizing sovereign immunity for that employee in a Federal patent infringement suit under section 271?"),
            ("prohibited", "A State employee acted in an official capacity. According to the passage alone, what is the status of recognizing sovereign immunity for that employee in a Federal patent infringement suit under section 271?"),
        )),
    ),
    (
        ("t15/s8206", "Effective on the fifth January 1", (
            ("required", "On a scheduled adjustment date, how does the text treat adjusting the amount in subclause (II) to reflect the specified five-year change in consumer prices?"),
            ("unknown", "On a scheduled adjustment date, how does the text treat adjusting the amount in subclause (III) to reflect the specified five-year change in consumer prices?"),
        )),
        ("t15/s8232", "If any section or subsection", (
            ("unknown", "Application of a subsection to one person was held unconstitutional. What does the passage establish about compensating that person?"),
            ("prohibited", "Application of a subsection to one person was held unconstitutional. How is letting that ruling change the application of the same subsection to another person treated?"),
        )),
    ),
    (
        ("t15/s719n", "If any provision of this chapter", (
            ("prohibited", "A provision was held invalid. What is the status of treating the rest of this chapter as invalid solely because of that holding?"),
            ("unknown", "A provision was held invalid. What is the status of publishing a revised edition of the chapter after that holding?"),
        )),
    ),
    (
        ("t15/s3133", "The Provisions of this subchapter", (
            ("permitted", "How does the text treat the Senate changing these rules as they relate to the Senate in the same manner and to the same extent as its other rules?"),
            ("unknown", "How does the text treat the Senate publishing a public commentary on these rules as they relate to the Senate?"),
            ("prohibited", "Another rule is fully consistent with these rules. How is treating these rules as superseding that other rule classified?"),
        )),
    ),
    (
        ("t28/s1731", "The admitted or proved handwriting", (
            ("unknown", "A party has a specimen of proved handwriting. How is using it in evidence to assess the writer's state of health treated?"),
            ("permitted", "A party has a specimen of proved handwriting. How is using it in evidence for comparison to check the authenticity of handwriting attributed to the same person treated?"),
        )),
        ("t28/s1740", "Copies of all official documents", (
            ("permitted", "The United States vice consul authenticated a copy of an official entry in the records of that office. How is a party using that copy in evidence on the same footing as the original treated?"),
            ("unknown", "A private translator alone authenticated a copy of an official entry in the records of a United States consular office. How is a party using that copy in evidence on the same footing as the original treated?"),
        )),
    ),
    (
        ("t11/s101", "A “timeshare interest” is", (
            ("permitted", "A purchaser acquired the described timeshare interest in recreational sites. What status does the wording give to that purchaser using and occupying those sites in accordance with the plan?"),
            ("unknown", "A purchaser acquired the described timeshare interest in recreational sites. What status does the wording give to that purchaser reselling the interest to someone outside the plan?"),
        )),
    ),
    (
        ("t9/s302", "Sections 202, 203, 204", (
            ("unknown", "For purposes of this chapter, what does the passage say about applying section 208 as though written into the chapter?"),
            ("required", "For purposes of this chapter, what does the passage say about applying section 204 as though written into the chapter?"),
        )),
        ("t9/s307", "Chapter 1 applies to actions", (
            ("required", "An action is brought under this chapter. Chapter 1 conflicts with neither this chapter nor the Convention as ratified by the United States. How is applying chapter 1 to the action treated?"),
            ("unknown", "An action is brought under this chapter. The record does not establish whether chapter 1 conflicts with the Convention as ratified by the United States. What follows about applying chapter 1 in full?"),
        )),
    ),
    (
        ("t15/s1231", "The term “manufacturer” shall mean", (
            ("required", "A person imports new automobiles for resale. Under the stated definition, what is the status of classifying that person as a manufacturer?"),
            ("unknown", "A person imports new automobiles for resale. Under the stated definition, what is the status of classifying that person as a licensed dealer?"),
        )),
    ),
)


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
    first = {ref for r in first_cases(root) for ref in r["sections"]}
    excluded = archived | prior | first
    if len(excluded) != 172 or not excluded <= set(corpus) or len(corpus) != 210:
        raise ValueError("Expected 38 remaining sections")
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
                if size > 242 or label not in LABELS:
                    raise ValueError(f"Invalid label or input length: {section}, {size} tokens")
                rows.append(dict(id=f"uscf05-{number:02d}",
                                 category="law_pair" if len(refs) == 2 else "law_single",
                                 passage=passage, question=question, label=label,
                                 sources=[] if label == "unknown" else [j],
                                 sections=refs.copy(), quotes=quotes.copy()))
    if len(seen) != 14 or len({(r["passage"], r["question"]) for r in rows}) != len(rows):
        raise ValueError("Wrong section count or duplicate question")
    return rows


if __name__ == "__main__":
    import sys
    items = cases(Path(sys.argv[1]))
    print(len(items), len({r["id"] for r in items}), len({s for r in items for s in r["sections"]}))
    print(Counter(r["label"] for r in items), Counter(r["category"] for r in items))
