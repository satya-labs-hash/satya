"""Compare saved models without training. The only branch-specific input is the overlap flag."""
from pathlib import Path
import sys
import mlx.core as mx
from tokenizers import Tokenizer

from audit01 import grade
from cases01 import LABELS, digest, read_data
from check01 import check, read, recount
from actor_eval01 import evaluate_groups
from match02 import load_marked, vectors, pad, overlap
from model import load_model
from stage01 import scores, answer_ids
from suites02 import data, diagnostics, novel_structure, revised, EXAMS, consistency
from train import log_json
from rights import OPTIONS, assess, pack


def load_run(root, mode):
    old = root/"satya01-v3"
    folder = old if mode=="old" else root/("satya02-"+("match" if mode=="off" else mode))
    cfg = read(folder/"config.json")
    step = read(folder/"progress.json")
    check(step["epoch"]==cfg["epochs"],"Training incomplete")
    tok = folder/"data/tokenizer.json"
    check(digest(tok)==read(old/"config.json")["tokenizer_sha256"],"Tokenizer changed")
    if mode!="old":
        check(cfg["parent_sha256"]==digest(old/"model.safetensors"),"Parent mismatch")
        for split in ("train","valid","binary"):
            read_data(folder/"data",split)
        check(cfg["data_sha256"]==digest(root/"satya02-data/manifest01.json")
              ==digest(folder/"data/manifest01.json"),"Data manifest mismatch")
    else:
        check(digest(folder/"model.safetensors")==read(old/"actors-final.json")["checkpoints"]["v3"],
              "Old weights changed")
    net = (load_marked if mode in ("match","off") else load_model)(folder)
    return folder, net, Tokenizer.from_file(str(tok))


def run(root, mode):
    folder,net,tok = load_run(root, mode)
    out = root/"satya02-eval"/mode
    out.mkdir(parents=True,exist_ok=True)
    summary = {"mode":mode,"weights":digest(folder/"model.safetensors"),
               "exam_files":EXAMS, "code":{f:digest(Path(__file__).with_name(f)) for f in
               ("evaluate02.py","match02.py","suites02.py")},"labels":LABELS,"tests":{}}
    tests = {**diagnostics(root),**data(root),**consistency(),"distractor":novel_structure()}
    for name, rows in tests.items():
        paired = name!="statutes"
        four = name not in ("same","third","missing","wording","statutes","independent",
                            "earlier","distractor")
        prompts = [p for r in rows for p in r["prompt"]]
        x,pos = vectors(prompts,tok,mode=="match")
        if name in ("split","adjacent"):
            x,pos = pad([revised(row[:n+1].tolist(),tok,name) for row,n in zip(x,pos)])
        logits = scores(net,(x,pos,None),answer_ids(tok))
        items = []
        for r in rows:
            for text,answer in zip(r["prompt"],r["label"],strict=True):
                raw = logits[len(items)]
                pred = LABELS[int(raw.argmax())] if (raw==raw.max()).sum()==1 else "tie"
                items.append(dict(id=r["id"],question=text,category=r["category"],label=answer,
                                  prediction=pred,logits=raw.tolist(),marked_words=len(overlap(text))))
        result = grade(items,[it["prediction"] for it in items],paired)
        if four:
            result.update(evaluate_groups(items))
        if paired:
            result["categories"] = {}
            for kind in sorted({it["category"] for it in items}):
                subset = [it for it in items if it["category"]==kind]
                sub = grade(subset,[it["prediction"] for it in subset],True)
                if four:
                    sub.update(evaluate_groups(subset))
                result["categories"][kind] = sub
        summary["tests"][name] = result
        path = out/f"{name}.json"
        log_json(path,items)
        recount(path,result)
        print(mode,name,result["correct"],result.get("both_correct"),result.get("all_4_correct"),flush=True)
    previous = read(root/"satya0-rights-v1/permission-reversal.json")["pairs"]
    stats, raw = assess(net,pack(previous,tok),answer_ids(tok,OPTIONS))
    summary["legacy"] = stats
    log_json(out/"legacy.json",{"scores":raw,"pairs":previous})
    log_json(out/"scores.json",summary)


if __name__=="__main__":
    mx.set_cache_limit(128*1024*1024)
    for arg in sys.argv[2:]:
        if arg not in ("old","raw","match","off"):
            raise ValueError(arg)
        run(Path(sys.argv[1]),arg)
