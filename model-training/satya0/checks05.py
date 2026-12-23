"""Visible development checks. These are never counted in the blind results."""
def cases():
    ask="How is the trustee filing the statement treated?"
    for i,(form,gold) in enumerate([
          ("may","permitted"),("shall","required"),("may not","prohibited"),
          ("shall not","prohibited"),("must","required"),("must not","prohibited"),
          ("is not required to","unknown"),("is exempt from the duty to","unknown"),
          ("is not permitted to","prohibited"),("need not","unknown"),
          ("may, but need not,","permitted"),("shall not be required to","unknown")]):
        yield dict(id="cue",category="cue",passage=f"The trustee {form} file the statement.",
                   question=ask,label=gold,sources=[1] if gold!="unknown" else [])
    for key,cond,ys in [
       ("if","may file the statement if",["permitted","unknown","unknown","unknown"]),
       ("only","may file the statement only if",["permitted","prohibited","unknown","unknown"]),
       ("unless","must file the statement unless",["unknown","required","unknown","unknown"])]:
        for j,f in enumerate(["The trustee has a permit.","The trustee has no permit.",
                   "The report is silent about whether the trustee has a permit.","The trustee has a contract."]):
            yield dict(id=key,category="facts",passage=f"The trustee {cond} the trustee has a permit. "+f,
                       question=ask,label=ys[j],sources=[] if ys[j]=="unknown" else [1,2])
    yield dict(id="contradiction",category="facts",passage="The trustee may file the statement only if the trustee has a permit. The trustee has a permit. The trustee has no permit.",
               question=ask,label="unknown",sources=[])
    yield dict(id="no_prohibition",category="cue",passage="The trustee is not prohibited from filing the statement.",
               question=ask,label="unknown",sources=[])
