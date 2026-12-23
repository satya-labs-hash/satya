"""English-only, local Satya-0.5b inference with explicit source sentences."""
import argparse
import json
from pathlib import Path
from binding04 import load as original_load,original,decision_rows
from reader05 import score,load05
from seal05 import check_locked
from freeze05 import config
from second05 import evaluate,load
from corpus05 import U
from check01 import check

class Reader:
    def __init__(self,root):
        from extract04 import load as backbone
        check_locked(root)
        self.settings=config(root)
        self.base=original_load(root)
        self.language=load05(root)
        self.extra=load(root)
        self.net,self.tokenizer=backbone(root)

    def predict(self,passage,question):
        from extract04 import extract
        p,q=passage.strip(),question.strip()
        if not q:
            raise ValueError("Missing question.")
        if not p:
            return dict(choice=U,reason="empty_input",citations=[],model_called=False)
        # Do not silently truncate. Source texts returned below always come from user input.
        data=extract(self.net,self.tokenizer,[dict(passage=p,question=q)])
        base=original(data,self.base[2])
        result=decision_rows(data,*self.base[:2],base)[0]
        row=data[0]
        locations=[t["sentence"] for t in row["clauses"]]
        ref=sorted({locations[j] for j in result["chosen"]})
        ranked=sorted(zip(locations,result["scores"]),key=lambda pair:-pair[1][0])
        prior=dict(v3=base[0],v4=result["prediction"],reason=result["reason"],route=row["route"],
                   best=ranked[0][0] if ranked else None,refs=ref,
                   coordinated=len(set(locations))!=len(locations))
        c=score(self.language,p,q,prior)
        response=evaluate(c,self.settings,self.extra)
        references=[]
        for j in response["sources"]:
            s=c["sentences"][j-1]
            check(s in p,"Unverifiable citation")
            references.append(dict(sentence=j,text=s))
        return dict(choice=response["answer"],reason=response["reason"],citations=references,
                    model_called=True,scope="English passage only. Experimental reading, not a legal decision.",
                    has_reference=bool(references),input_facts=[f for j,f in c["facts"] if j==0])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--passage",required=True)
    parser.add_argument("--question",required=True)
    args=parser.parse_args()
    try:
        print(json.dumps(Reader(args.root).predict(args.passage,args.question),ensure_ascii=False,indent=2))
    except ValueError as e:
        parser.error(str(e))

if __name__=="__main__":
    main()
