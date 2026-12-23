"""Final, immutable reader and transfer set. Earlier locks remain in force."""
import sys,json
from pathlib import Path
from lock06b import check_locked as prior,read,check,digest
from long06 import load_c
from retention04 import compare

def state(root):
    prior(root);load_c(root)
    code={k:digest(Path(__file__).with_name(k)) for k in
          ("long06.py","reader06c.py","audit06c.py","classify06c.py","final06.py","lock06c.py","relative06.py")}
    check(code["relative06.py"]=="2997786069d258247027d77ae5a45a69cc307b24016964a07ce9a2340ccd8d00","Exam changed")
    return dict(previous=digest(root/"satya06b/locked.json"),files=code,
                data={k:digest(root/"satya06c"/k) for k in ("long.npz","training.json","modifiers.jsonl")})
def check_locked(root):
    check(state(root)==read(root/"satya06c/locked.json"),"0.6c changed")
def seal(root):
    d=root/"satya06c"
    for k in ("old","prior","first","second"):
        for name,r in read(d/(k+".json")).items():
            for v in ("b","six","mid"):
                check(not r[v]["lost"] and not r[v]["unsafe"],"Changed earlier answers "+name)
    check(compare(root/"satya04/regression.jsonl",d/"old-archive.tsv","0.6c")["passes_strict_retention"],"Archive loss")
    f=d/"locked.json"
    if not f.exists():
        with f.open("x") as fh:json.dump(state(root),fh,indent=2)
    check_locked(root)
    print(digest(f))
if __name__=="__main__":seal(Path(sys.argv[1]))
