"""Offline English text reading. Answers are limited to the supplied passage."""
from pathlib import Path
import sys,json,argparse
from check01 import check
from binding04 import load,decision_rows,original
from extract04 import extract,load as load_backbone
from route04 import MARK

class Reader:
    def __init__(self,root):
        self.params,self.threshold,self.cfg=load(root)
        self.net,self.tok=load_backbone(root)

    def predict(self,passage,question):
        p=passage.strip()
        q=question.strip()
        if not q:
            raise ValueError("Provide an English question.")
        if not p:
            return dict(choice="unknown",reason="empty_input_guard",model_called=False,
                        citations=[],candidates=[])
        if not p.endswith((".", "!", "?",'."', ".”")):
            p+="."
        data=extract(self.net,self.tok,[dict(passage=p,question=q)])
        base=original(data,self.cfg)
        out=decision_rows(data,self.params,self.threshold,base)[0]
        row=data[0]
        answer=out["prediction"]
        passages=MARK.split(p)
        candidates=[]
        for index,(clause,scores) in enumerate(zip(row["clauses"],out["scores"])):
            n=clause["sentence"]
            check(clause["text"] in passages[n-1],"Incorrect citation")
            candidates.append(dict(sentence=n,fragment=clause["text"],sentence_text=passages[n-1],
                                   alignment=round(scores[0],6),selected=index in out["chosen"]))
        return dict(choice=answer,model_called=True,reader=row["route"],reason=out["reason"],
                    citations=[i for i in candidates if i["selected"]] if answer!="unknown" else [],
                    candidates=candidates,scope="supplied English text only",scores_are_probabilities=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--passage",required=True)
    p.add_argument("--question",required=True)
    args=p.parse_args()
    try:
        result=Reader(args.root).predict(args.passage,args.question)
    except ValueError as e:
        p.error(str(e))
    print(json.dumps(result,indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
