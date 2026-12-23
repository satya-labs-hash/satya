"""Local English passage reader. Single questions and JSONL batches share identical inference."""
import argparse,json,sys
from pathlib import Path
from reader07 import analyze_one,state,review
from corpus05 import U
from check01 import check

def result(r,ctx,decision):
    sources=decision["sources"]
    cites=[dict(sentence=i,text=ctx["sentences"][i-1]) for i in sources]
    check(all(t["sentence"]>0 and t["text"] in r["passage"] for t in cites),"Bad source pointer")
    for z in decision["provisions"]:
        check(ctx["sentences"][z["sentence"]-1][z["begin"]:z["end"]]==z["text"],"Missing original span")
    check(not (decision["answer"]==U and cites),"Abstention cited as affirmative support")
    return dict(choice=decision["answer"],reason=decision["reason"],citations=cites,
                candidate_subjects=decision["provisions"],assessment=decision.get("assessment"),
                input_facts=[s for i,s in ctx["facts"] if i==0],model_called=True,
                scope="Experimental short English passage reader. Identity and eligibility are estimates, not verified legal conclusions.")

class Reader:
    def __init__(self,root):
        from lock07 import check_locked
        from stable07 import load
        check_locked(root)
        self.config=state(root)
        self.net,self.tok=load(root)
    def predict_many(self,items):
        from stable07 import extract
        texts=[];slots=[];out=[]
        for r in items:
            p,q=r["passage"].strip(),r["question"].strip()
            if not q:raise ValueError("Missing question.")
            if not p:
                out.append(dict(choice=U,reason="empty_input",citations=[],candidate_subjects=[],assessment=None,input_facts=[],model_called=False))
            else:
                texts.append(dict(passage=p,question=q))
                slots.append(len(out));out.append(None)
        extract(self.net,self.tok,texts)
        for slot,r in zip(slots,texts,strict=True):
            c,b,v=analyze_one(r,self.config)
            out[slot]=result(r,c,review(c,b,v,self.config["model"]))
        return out
    def predict(self,passage,question):
        return self.predict_many([dict(passage=passage,question=question)])[0]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("--passage");ap.add_argument("--question")
    ap.add_argument("--jsonl",type=Path,help="Input file or - for stdin")
    args=ap.parse_args()
    if args.jsonl is None and (args.passage is None or not args.question):ap.error("Provide a passage and question.")
    if args.jsonl is not None and (args.passage is not None or args.question is not None):ap.error("Choose one input format.")
    reader=Reader(args.root)
    try:
        if args.jsonl is not None:
            with (args.jsonl.open() if str(args.jsonl)!="-" else sys.stdin) as fh:
                items=[json.loads(line) for line in fh if line.strip()]
            for item in reader.predict_many(items):print(json.dumps(item,ensure_ascii=False))
        else:
            print(json.dumps(reader.predict(args.passage,args.question),ensure_ascii=False,indent=2))
    except (KeyError,TypeError,ValueError) as exc:ap.error(str(exc))
if __name__=="__main__":main()
