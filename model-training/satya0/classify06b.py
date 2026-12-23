"""Read a short English provision. No gold labels, jurisdiction IDs or external services."""
import argparse,json
from pathlib import Path
from classify05 import Reader as Previous
from binding04 import original,decision_rows
from reader05 import score
from review06b import predict as report
from roles06 import load
from second05 import evaluate
from check01 import check
from corpus05 import U

class Reader(Previous):
    def __init__(self,root):
        from lock06b import check_locked
        check_locked(root)
        super().__init__(root)
        self.roles=load(root)

    def predict(self,passage,question):
        from extract04 import extract
        p,q=passage.strip(),question.strip()
        if not q:raise ValueError("Missing question.")
        if not p:return dict(choice=U,citations=[],candidate_subjects=[],reason="empty_input",model_called=False)
        data=extract(self.net,self.tokenizer,[dict(passage=p,question=q)])
        v3=original(data,self.base[2])
        v4=decision_rows(data,*self.base[:2],v3)[0]
        nums=[t["sentence"] for t in data[0]["clauses"]]
        refs=sorted({nums[i] for i in v4["chosen"]})
        ranked=sorted(zip(nums,v4["scores"]),key=lambda item:-item[1][0])
        prior=dict(v3=v3[0],v4=v4["prediction"],refs=refs,reason=v4["reason"],route=data[0]["route"],
                   best=ranked[0][0] if ranked else None,coordinated=len(nums)!=len(set(nums)))
        c=score(self.language,p,q,prior)
        base=evaluate(c,self.settings,self.extra)
        pred=report(c,base,self.roles)
        cites=[dict(sentence=i,text=c["sentences"][i-1]) for i in pred["sources"]]
        for entry in cites:check(entry["text"] in p,"Invalid citation")
        for a in pred["provisions"]:
            check(c["sentences"][a["sentence"]-1][a["begin"]:a["end"]]==a["text"],"Invalid subject span")
        return dict(choice=pred["answer"],reason=pred["reason"],citations=cites,model_called=True,
                    candidate_subjects=pred["provisions"],input_facts=[f for j,f in c["facts"] if not j],
                    scope="0.6b Experimental English text reading only. Candidate spans are unverified and can include other provisions.")

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("--passage",required=True)
    ap.add_argument("--question",required=True)
    a=ap.parse_args()
    try:print(json.dumps(Reader(a.root).predict(a.passage,a.question),indent=2,ensure_ascii=False))
    except ValueError as e:ap.error(str(e))
