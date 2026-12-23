"""Independent synthetic controls for identifying a party in a short rule.

Every pair changes just the party in the question. The same instructions and
questions are used across all three controls. No external law is assumed.
"""
from itertools import product


_CONTEXTS = (
    (("Lena", "Ivo", "Ruth"),
     ("open the side gate", "ring the bell", "move the bench")),
    (("North Press", "Oak Books", "Blue Ink"),
     ("print the map", "sell the guide", "publish the story")),
    (("Asha", "Ben", "Nora"),
     ("reserve the hall", "move the piano", "record the concert")),
    (("Elm Club", "West Team", "Lake Union"),
     ("use the field", "book the court", "borrow the net")),
)

_INSTRUCTION = "If the rule does not name a party, that party's status cannot be determined."
_QUESTIONS = (
    "What is the status of this action for {who}?",
    "How does the rule treat a request by {who} to {act}?",
)
_WORDING = (
    ("{who} may {act}.", "{who} must not {act}."),
    ("The rule allows {who} to {act}.", "The rule forbids {who} to {act}."),
    ("{who} has permission to {act}.", "{who} is forbidden to {act}."),
    ("{who} is allowed to {act}.", "{who} is not allowed to {act}."),
)


def _make(index, category, clauses, queried, act, question, wording):
    policy = dict(clauses)
    assert len(policy) == len(clauses)
    rule = " ".join(wording[denied].format(who=who, act=act) for who, denied in clauses)
    return {
        "id": f"control02-{category}-{index:03d}",
        "category": category,
        "prompt": [f"{_INSTRUCTION} {rule} " + question.format(who=who, act=act)
                   for who in queried],
        "label": [("permitted", "prohibited")[policy[who]] if who in policy else "unknown"
                  for who in queried],
    }


def cases():
    """Return 96 pairs each for same status, irrelevant third party, and missing party."""
    result = []
    for context, (names, actions) in enumerate(_CONTEXTS):
        for position, act in enumerate(actions):
            # Each name takes each role once. A third clause, if used, appears
            # equally often at the beginning, middle, and end of the rule.
            a, b, c = names[position:] + names[:position]
            for reverse_rule, denied, style in product(range(2), repeat=3):
                reverse_query = style ^ (context % 2)
                distractor_denied = style ^ (context // 2)
                for category in ("same", "third", "missing"):
                    other = denied if category == "same" else 1 - denied
                    clauses = [(a, denied), (b, other)]
                    if reverse_rule:
                        clauses.reverse()
                    if category == "third":
                        clauses.insert(position, (c, distractor_denied))
                    queried = [a, c if category == "missing" else b]
                    if reverse_query:
                        queried.reverse()
                    result.append(_make(len(result) // 3, category, clauses, queried,
                                        act, _QUESTIONS[style], _WORDING[context]))
    return result
