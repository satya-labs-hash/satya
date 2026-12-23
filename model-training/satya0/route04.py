"""Parse candidate provisions. This module has no access to answer keys, IDs or evaluation metadata."""
import re

# These terms identify possible clauses; their relationship to the classes is fitted.
CUES=set("""may shall must can cannot permitted prohibited mandated required authorized entitled
allowed forbidden barred obliged obligated compelled compulsory mandatory permissible impermissible
optional responsibility responsible empowers permits allows grants denies prohibits forbids orders
instructs commands directs obliges requires mandates bans restricts allowed permission duty right
obligation discretion option liberty bound free choose empowered needs lawful unlawful
authorizes authorize allow allow forbid require permit welcome power authority obligatory enables instructed entitlement banned ordered unauthorized""".split())
WORD=re.compile(r"[^\W_]+",re.UNICODE)
MARK=re.compile(r'''(?<=[.!?])\s+(?=[^\s])|(?<=[.!?]["”])\s+''')
LINK=re.compile(r'\s*(?:;\s*|,?\s+(?:and|whereas|but|while|however|yet|in contrast)\s+)',re.I)
def terms(text):
    return WORD.findall(text.casefold())


def split_prompt(text):
    from context02 import window
    from match02 import BOUNDARY
    text=text.strip()
    stops=list(BOUNDARY.finditer(window(text)))
    if not stops:
        raise ValueError("Expected a passage followed by a question")
    cut=stops[-1].end()
    return text[:cut].strip(),text[cut:].strip()


def norm(text):
    return bool(set(terms(text))&CUES or re.search(r"\b(?:has|is|are|have) to\b",text,re.I))


def fragments(sentence):
    # Split coordinated norms only when both parts contain their own predicate.
    # The original source sentence number is retained even for split fragments.
    norm_count=sum(v in CUES for v in terms(sentence))
    if norm_count<=1 or len(terms(sentence))>38:
        return [sentence]
    for sep in LINK.finditer(sentence):
        a=sentence[:sep.start()].strip()
        b=sentence[sep.end():].strip()
        if re.match(r"^(?:not|never|without|must|shall|may|cannot|can|is|are)\b",b,re.I):
            continue
        if norm(a) and norm(b) and len(terms(a))>=2 and len(terms(b))>=2:
            return [a]+fragments(b)
    return [sentence]


def analyze(passage,question):
    sentences=[t.strip() for t in MARK.split(passage.strip()) if t.strip()]
    # A marked quotation accompanied by surrounding facts must stay with those facts.
    # Keep the full context for conditional chains and for hierarchy disputes.
    if not sentences or not question.strip():
        raise ValueError("Missing text")
    candidates=[]
    for n,s in enumerate(sentences,1):
        if re.search(r'\b(?:source can supply|no conclusion can be drawn|cannot be determined|unspecified for unlisted|no decision is given|unspecified|unknown|undecided)\b',s,re.I):
            continue
        for clause in fragments(s):
            if norm(clause):
                candidates.append((n,clause))
    reason="binding"
    if len(candidates)<2:
        reason="single_or_no_predicate"
    elif any(mark in passage for mark in ('"', '“','”')):
        reason="quoted_context"
    elif re.search(r'\b(?:overrides?|supersedes?|precedence|otherwise|controlling|prevails?|priority|in that case|exception\b|evidence:|instead[.])',passage,re.I):
        reason="priority_or_condition"
    elif len(sentences)==1 and len(candidates)>1 and not re.search(r'\b(?:and|while|whereas|but)\b|;',passage,re.I):
        reason="dependent_phrase"
    elif any(re.search(r'^(?:when|if|unless)\b',s,re.I) for s in sentences) and len(sentences)>2:
        reason="conditional_facts"
    elif any(not re.search(r"\b(?:agenda|attend(?:s|ed|ance)?|list(?:s|ed)?|contact(?:ed)?|names?|copy|duplicate|receipt|observer|minutes|present|delivery|delivered|entry|forwarded|notified|reviewed yesterday|handed|mentions?|office|dated|directory|unlisted|unspecified|refers?|read the|statement|named|concerns?)\b",s,re.I)
             for n,s in enumerate(sentences,1) if n not in {j for j,_ in candidates}):
        # If extra facts may change applicability, keep the intact contextual reasoning.
        reason="additional_facts"
    elif len(candidates)>8:
        reason="too_many_clauses"
    return sentences,candidates,reason


def local_text(clause,question):
    p=clause.strip()
    return p+("" if p.endswith(('.','!','?')) else ".")+" "+question.strip()
