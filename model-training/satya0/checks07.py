"""Visible development checks for contrastive scope. Never used as an independent exam."""
from pathlib import Path
import sys
from audit07 import evaluate,record
from reader07 import state
from corpus05 import U,P,B,D
def cases():
    bank=[
      ("The director of the river bureau may inspect the logs.",
       "inspecting the logs",P,["the river bureau director","the director of the river bureau"],["the deputy director of the river bureau","the bookkeeper of the river bureau"]),
      ("A pilot who holds a lake permit shall carry the radio.",
       "carrying the radio",D,["a pilot with a lake permit","a pilot who holds a lake permit"],["a pilot","a pilot with no lake permit","a pilot whose permit status is unknown","a pilot who only applied for a lake permit","a pilot with an ocean permit"]),
      ("An instructor who has completed the safety course may open the studio.",
       "opening the studio",P,["an instructor who completed the safety course"],["an instructor who never completed the safety course","an instructor","an instructor who plans to complete the safety course"]),
      ("A painter employed by the gallery shall not sell the mural.",
       "selling the mural",B,["a painter employed by the gallery"],["a painter not employed by the gallery","a gallery visitor","a painter whose employer is unknown"]),
      ("A mechanic except one appointed by the city may certify the brakes.",
       "certifying the brakes",P,["a mechanic not appointed by the city"],["a mechanic appointed by the city","a mechanic whose appointment is unknown"]),
      ("A courier who has received a written permit and passed the road exam may collect the parcel.",
       "collecting the parcel",P,["a courier who has received a written permit and passed the road exam"],
       ["a courier with a written permit","a courier who passed the road exam","a courier who has received a written permit but did not pass the road exam"]),
      ("The holder of a district pass may inspect the records.",
       "inspecting the records",P,["the holder of a district pass"],["a person who applied for a district pass","the assistant of the holder of a district pass"])]
    for i,(p,action,y,yes,no) in enumerate(bank):
        for j,a in enumerate(yes+no):
            yield dict(id="check-%d"%i,category="control",passage=p,question="What is the status of "+a+" "+action+"?",
                       label=y if j<len(yes) else U,sources=[1] if j<len(yes) else [])
def run(root):
    from stable07 import extract,load
    rows=list(cases())
    raw=extract(*load(root),[dict(passage=r["passage"],question=r["question"]) for r in rows])
    from cases01 import digest
    import json
    f=root/"satya07/control-raw.jsonl"
    f.write_text("".join(json.dumps(r)+"\n" for r in raw))
    answers=evaluate(state(root),raw,rows)
    for a in answers:
        if a["answer"]!=a["label"]:print(a["question"],a["label"],a["answer"],a["assessment"])
    record(root/"satya07","checks",answers)
if __name__=="__main__":run(Path(sys.argv[1]))
