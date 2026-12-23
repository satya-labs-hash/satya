"""Paired English rule-reading diagnostics for a causal language model.

All rules are synthetic. Each pair has a fixed set of completions. The first
substitution makes the first completion correct and the second reverses it.
Keep these texts out of training and tokenizer fitting.
"""

from math import isfinite
from typing import NamedTuple


class Pair(NamedTuple):
    category: str
    skill: str
    prompt: str
    changes: tuple[str, str]
    choices: tuple[str, str]


PAIRS = (
    Pair("amount", "recall",
         "The filing fee is {} dollars. The amount charged to file is",
         ("ten", "twenty"), (" ten", " twenty")),
    Pair("amount", "recall",
         "A refund cannot exceed {} dollars. The maximum refund is",
         ("fifty", "thirty"), (" fifty", " thirty")),
    Pair("amount", "application",
         "Claims of at least {} dollars qualify. All others fail. A claim for 40 dollars",
         ("40", "41"), (" qualifies", " fails")),
    Pair("amount", "application",
         "A deposit above {} dollars is refused. All others are accepted. A deposit of 50 dollars is",
         ("49", "50"), (" refused", " accepted")),
    Pair("amount", "application",
         "Claims below {} dollars are eligible. All others are ineligible. A claim for 80 dollars is",
         ("81", "80"), (" eligible", " ineligible")),
    Pair("amount", "application",
         "A fee applies to payments of {} dollars or more. Smaller payments are free. A payment of 25 dollars is",
         ("30", "20"), (" free", " charged")),

    Pair("deadline", "recall",
         "The rule allows {} days to appeal. The time allowed for an appeal is",
         ("five", "ten"), (" five", " ten")),
    Pair("deadline", "recall",
         "The last day for registration is {}. Registration ends on",
         ("Friday", "Monday"), (" Friday", " Monday")),
    Pair("deadline", "application",
         "A notice filed by day {} is timely. Later notices are late. Notice filed on day 8 is",
         ("7", "8"), (" late", " timely")),
    Pair("deadline", "application",
         "Requests arriving before day {} are timely. All others are late. A request received on day 10 is",
         ("11", "10"), (" timely", " late")),
    Pair("deadline", "application",
         "A permit is valid through day {} and then expires. On day 16 the permit is",
         ("15", "16"), (" expired", " valid")),
    Pair("deadline", "application",
         "Filings on or after day {} are valid. Earlier filings are void. A filing on day 4 is",
         ("4", "5"), (" valid", " void")),

    Pair("right", "recall",
         "Only the {} may cancel the order. The right to cancel belongs to the",
         ("buyer", "seller"), (" buyer", " seller")),
    Pair("right", "recall",
         "The {} alone may inspect the file. The only party entitled to inspect it is the",
         ("owner", "tenant"), (" owner", " tenant")),
    Pair("right", "application",
         "Only the {} may appeal. An appeal by the seller is",
         ("buyer", "seller"), (" barred", " allowed")),
    Pair("right", "application",
         "The {} alone may request a copy. A request by the tenant is",
         ("tenant", "owner"), (" allowed", " barred")),
    Pair("right", "application",
         "Only a {} may vote. A vote cast by a visitor is",
         ("member", "visitor"), (" invalid", " valid")),
    Pair("right", "application",
         "Only the {} has access to the report. Access for the client is",
         ("client", "agent"), (" granted", " denied")),

    Pair("duty", "recall",
         "The {} must store the record. The duty to store it falls on the",
         ("clerk", "judge"), (" clerk", " judge")),
    Pair("duty", "recall",
         "The {} must pay the entry fee. The party responsible for payment is the",
         ("guest", "host"), (" guest", " host")),
    Pair("duty", "application",
         "Only the {} must give notice. For the owner, giving notice is",
         ("owner", "tenant"), (" mandatory", " optional")),
    Pair("duty", "application",
         "The {} alone must sign the form. For the seller, a signature is",
         ("buyer", "seller"), (" optional", " required")),
    Pair("duty", "application",
         "Every {} must register. Registration is voluntary for all others. Registration for a member is",
         ("member", "guest"), (" required", " voluntary")),
    Pair("duty", "application",
         "A {} must keep receipts. All other parties are exempt. A client is",
         ("broker", "client"), (" exempt", " obligated")),

    Pair("exception", "recall",
         "All fees apply except the {} fee. The only fee waived is the",
         ("entry", "exit"), (" entry", " exit")),
    Pair("exception", "recall",
         "All orders require review except {} orders. The orders exempt from review are",
         ("urgent", "routine"), (" urgent", " routine")),
    Pair("exception", "application",
         "Every applicant pays a fee except a {}. For a student the fee is",
         ("student", "teacher"), (" waived", " due")),
    Pair("exception", "application",
         "All documents are public except {} records, which are private. Tax records are",
         ("medical", "tax"), (" public", " private")),
    Pair("exception", "application",
         "Copies are banned except for {} use, which is allowed. A copy for personal use is",
         ("personal", "commercial"), (" allowed", " banned")),
    Pair("exception", "application",
         "All hearings are open except {} hearings, which are closed. A routine hearing is",
         ("routine", "urgent"), (" closed", " open")),
)


def _summarize(rows):
    questions = [question for row in rows for question in row["questions"]]
    correct = sum(question["correct"] for question in questions)
    both = sum(row["both_correct"] for row in rows)
    return {
        "questions": len(questions),
        "correct": correct,
        "accuracy": correct / len(questions),
        "ties": sum(question["prediction"] is None for question in questions),
        "pairs": len(rows),
        "both_correct": both,
        "pair_accuracy": both / len(rows),
        "pairs_with_ties": sum(row["has_tie"] for row in rows),
    }


def run(score):
    """Call score(prompt, completion) for each continuation. Higher is better.

    Ties within 1e-6 count as unanswered and stay in the denominator.
    """
    rows = []
    for index, pair in enumerate(PAIRS, 1):
        questions = []
        for expected, change in enumerate(pair.changes):
            prompt = pair.prompt.format(change)
            scores = [float(score(prompt, choice)) for choice in pair.choices]
            if not all(map(isfinite, scores)):
                raise ValueError(f"Non-finite score in pair {index}")
            prediction = None
            if abs(scores[0] - scores[1]) > 1e-6:
                prediction = pair.choices[scores.index(max(scores))]
            answer = pair.choices[expected]
            questions.append({
                "prompt": prompt,
                "scores": dict(zip(pair.choices, scores)),
                "answer": answer,
                "prediction": prediction,
                "correct": prediction == answer,
            })
        rows.append({
            "id": index,
            "category": pair.category,
            "skill": pair.skill,
            "questions": questions,
            "both_correct": all(question["correct"] for question in questions),
            "has_tie": any(question["prediction"] is None for question in questions),
        })

    result = {"summary": _summarize(rows), "pairs": rows}
    for field in ("category", "skill"):
        result[f"by_{field}"] = {
            key: _summarize([row for row in rows if row[field] == key])
            for key in sorted({row[field] for row in rows})
        }
    return result
