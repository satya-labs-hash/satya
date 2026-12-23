"""Exercise the CLI on both sides of an existing pair, plus the explicit missing-input guard."""
import json
from pathlib import Path
import sys
import subprocess
from check01 import read,check

def run(folder):
    tests=read(folder/"eval/readout/final_law_actor.json")[:2]
    result=[]
    for i in range(3):
        row=tests[i%2]
        passage,question=row["question"].rsplit(". ",1)
        args=[sys.executable,str(Path(__file__).with_name("classify03.py")),str(folder),
              "--passage",passage+"." if i<2 else "","--question",question]
        pred=json.loads(subprocess.check_output(args,text=True))
        check(pred["model_called"]==(i!=2),"Unexpected inference path")
        check(pred["choice"]==(row["prediction"] if i<2 else "unknown"),"CLI decision differs")
        result.append(pred)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    run(Path(sys.argv[1]))
