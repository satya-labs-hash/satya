"""Review role conflicts using a second span from the whole sentence; never consult labels."""
import re
from long06 import span,load_c
from roles06 import frame,keys,terms,comparison,forward,sigmoid,focus
from context06 import has
from review06b import predict as previous,refocus
from reader06 import clauses
from second05 import output
from corpus05 import U

def verify(c,base,b,model):
    if len(c["choices"])!=1:return b
    t=c["choices"][0];s=t["text"]
    modal=frame(s)
    if not modal or len(clauses(t["main"]))>1:return b
    prefix=s[:modal[0].start()]
    h=span(s,model["long"])
    if not keys(h) or h.lower() in ("it","he","she","they","who","which","there"):return b
    complex_np=has(r"\b(?:who|that|which|whose|serving|having|engaged)\b",prefix)
    yearly=has(r"^(?:each|every|any|this) (?:calendar |fiscal )?(?:year|quarter|month|week|day)\b",prefix)
    embedded=has(r"\bby\b",prefix) and h in prefix and prefix.index(h)>prefix.lower().find(" by ")
    if modal[1] and not embedded:return b
    prev=b["provisions"]
    if complex_np or yearly or embedded:
        if len(prev)<=1 and not has(r"\b(?:said|ruled|provides?|states?|says?) that\b",prefix):
            offset=s.index(h)
            prev=[dict(sentence=t["index"],text=h,begin=offset,end=offset+len(h))]
    def result(p):
        return dict(answer=p["answer"],reason=p["reason"],sources=p["sources"],provisions=prev)
    q=refocus(c["q"]);f=focus(q)
    after=s[modal[0].end():]
    # Use the predicate to disambiguate titles that contain an earlier -ing word.
    candidate=None
    relevant=keys(after)[:5]
    for m in re.finditer(r'\b(\w+ing)\b',f,re.I):
        if not m.start():continue
        w=keys(m[0])
        if w and w[0] in relevant:
            candidate=f[:m.start()].strip()
            break
    x,z=comparison(s,q,h)
    actor=candidate or z["actor"]
    if not actor:return result(b)
    support=float(sigmoid(forward(x,model["scope"]))[0])
    # An explicit negative qualification in the subject cannot be erased by the common title.
    rel=re.split(r'\b(?:whose|who|that|which)\b',h,1,flags=re.I)
    if complex_np and len(rel)>1 and set(keys(rel[0]))<=set(keys(actor)):
        if has(r'\b(?:never|not|without)\b',actor) and not has(r"\b(?:not|without|never)\b",h) and len(set(keys(actor))&set(keys(rel[1])))>=2:
            return result(output(U,"negative_qualification"))
        if (b["reason"] in ("different_subject","changed_institution_or_position")
            and not has(r"\b(?:never|not|without|different|another|deputy|assistant|vice)\b",actor)
            and set(keys(rel[0])) and set(keys(actor))&set(keys(rel[1]))):
            # Avoid a veto based only on an extracted suffix, never create a new determination.
            return result(base)
    if embedded and has(r"\b(?:benefit of|on behalf of|payable to)\b",prefix):
        if not set(keys(actor))&set(keys(h)) and set(keys(actor))<=set(keys(prefix)) and support<.15:
            return result(output(U,"beneficiary_not_actor"))
    if has(r"^((?:the|an?) )?(?:deputy|vice|assistant|acting|former)\b",actor) and set(keys(h))<set(keys(actor)) and support<.06:
        return result(output(U,"distinct_title"))
    if has(r"\b(?:without .{1,40} authority|with no .{1,40} role)\b",actor) and support<.25 and candidate:
        return result(output(U,"explicitly_different_capacity"))
    if yearly and "consultation" in prefix.lower() and support<.1:
        secondary=prefix.lower().split("consultation")[-1]
        if len(set(keys(actor))&set(keys(secondary))-set(keys(h)))>=1:
            return result(output(U,"consulted_party_only"))
    return result(b)
def predict(c,base,model):
    b=previous(c,base,model)
    return verify(c,base,b,model)
