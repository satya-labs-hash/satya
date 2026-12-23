"""CPU-only verification of scores, input/label equality, saved weights and controls."""
import sys
from pathlib import Path
import json
from collections import Counter

from check01 import read, check, recount
from cases01 import digest, read_data, LABELS
from suites02 import EXAMS, revised
from tokenizers import Tokenizer


def verify(root):
    variants = ("old","raw","match","off")
    paths = {k:root/("satya01-v3" if k=="old" else "satya02-"+("match" if k=="off" else k))
             for k in variants}
    references = {}
    totals = {}
    ref_legacy = None
    for mode in variants:
        base = paths[mode]
        folder = root/"satya02-eval"/mode
        results = read(folder/"scores.json")
        check(results["weights"]==digest(base/"model.safetensors"),"Weights changed")
        check(results["exam_files"]==EXAMS,"Exam manifest changed")
        for source, expected in {**EXAMS,**results["code"]}.items():
            check(digest(Path(__file__).with_name(source))==expected,"Source file changed")
        for test,summary in results["tests"].items():
            path = folder/f"{test}.json"
            pairs = recount(path,summary)
            check(references.setdefault(test,pairs)==pairs, "Model inputs or answer key differ")
            items = read(path)
            if "groups_4" in summary:
                same = sum(a["prediction"]==b["prediction"]!="tie" for a,b in zip(items[::2],items[1::2]))
                check(summary["same_prediction_for_opposite_applicants"]==same,"Wrong same-answer count")
                check(summary["groups_4"]*4==len(items),"Wrong group total")
            for it in items:
                check(it["label"] in LABELS and len(it["logits"])==4,"Bad label")
            totals[(mode,test)]=summary.get("all_4_correct",summary.get("both_correct",summary["correct"]))
        baseline = read(folder/"legacy.json")
        if ref_legacy is None:
            ref_legacy=baseline["pairs"]
        check(ref_legacy==baseline["pairs"],"Legacy questions changed")
        gold = [y for pair in ref_legacy for text,y in pair]
        flags = [v[y]>v[1-y] for y,v in zip(gold,baseline["scores"],strict=True)]
        check(sum(a and b for a,b in zip(flags[::2],flags[1::2]))==results["legacy"]["both_correct"],
              "Wrong legacy result")
        print(mode,"checked",len(results["tests"]),"sets. Legacy pairs:",results["legacy"]["both_correct"])
    trained = set()
    for mode in ("raw","match"):
        branch = paths[mode]
        config = read(branch/"config.json")
        check(config["parent_sha256"]==digest(paths["old"]/"model.safetensors"),"Parent changed")
        check(config["data_sha256"]==digest(branch/"data/manifest01.json"),"Manifest changed")
        data = branch/"data"
        for split in ("train","valid","binary"):
            if split=="binary":
                trained.update(p for p,_ in read_data(data,split))
                continue
            texts = [p for row in read_data(data,split) for p in row["prompt"]]
            check(len(texts)==len(set(texts)),"Duplicate question")
            if split=="train":
                train_set=set(texts)
            else:
                check(not train_set.intersection(texts),"Validation overlap")
            trained.update(texts)
        state = read(branch/"progress.json")
        history = [json.loads(line) for line in (branch/"history.jsonl").read_text().splitlines()]
        selected = min((row for row in history if "valid" in row and row["epoch"]>0),
                       key=lambda row:row["valid"]["loss"])["epoch"]
        check(state["epoch"]==config["epochs"]==3 and state["best_epoch"]==selected and state["steps"]==1512,
              "Not the completed run")
    settings = [read(paths[m]/"config.json") for m in ("raw","match")]
    check(all(settings[1][k]==v for k,v in settings[0].items()),"Training settings differ")
    unseen = [p for name in ("unseen","missing","same","third") for p,y in references[name]]
    check(len(set(unseen))==len(unseen)==1088 and not trained.intersection(unseen),"Unseen overlap")
    diag = root/"satya02-diagnosis"
    tokenizer = Tokenizer.from_file(str(paths["old"]/"data/tokenizer.json"))
    for before,after in zip(read(diag/"original.json"),read(diag/"split_only.json"),strict=True):
        check(revised(before["ids"],tokenizer,"split")==after["ids"],"Split inputs changed")
        check(len(revised(before["ids"],tokenizer,"adjacent"))==len(after["ids"]),"Control length off")
    checks = read(diag/"results.json")
    for test,row in checks["tests"].items():
        key = "split" if test=="split_only" else test
        check(totals[("old",key)]==row["four"],"Original baseline differs")
    print("All item scores and counts verified. Order:",*variants)
    for name in references:
        print(name,*[totals[(mode,name)] for mode in variants])
    if not (root/"satya02-repeat").exists():
        return
    branch=root/"satya02-repeat"
    cfg=read(branch/"config.json")
    progress=read(branch/"progress.json")
    check(cfg["parent_sha256"]==digest(paths["match"]/"model.safetensors"),"Incorrect repeat parent")
    check(cfg["data_sha256"]==digest(branch/"data/manifest01.json"),"Changed repeat manifest")
    check(progress["epoch"]==3 and progress["steps"]==1296,"Incomplete repeat run")
    log=[json.loads(s) for s in (branch/"history.jsonl").read_text().splitlines()]
    best=min((x for x in log if "valid" in x and x["epoch"]>0),key=lambda x:x["valid"]["loss"])
    check(best["epoch"]==progress["best_epoch"],"Wrong repeat selection")
    follow=("old","raw","match","suppress","repeat")
    for mode in follow:
        folder=root/"satya02-eval"/mode
        result=read(folder/"followup.json")
        check(result["weights"]==digest(paths.get(mode,branch)/"model.safetensors"),"Weights changed")
        for name,checksum in result["checksums"].items():
            check(digest(Path(__file__).with_name(name))==checksum,"Follow-up code changed")
        for name,summary in result["tests"].items():
            rows=recount(folder/(name+".json"),summary)
            check(references.setdefault(name,rows)==rows,"Different repeat input")
            totals[mode,name]=summary.get("all_4_correct",summary.get("both_correct",summary["correct"]))
    for split in ("train","valid"):
        prompts=[p for r in read_data(branch/"data",split) for p in r["prompt"]]
        check(len(prompts)==len(set(prompts)),"Duplicate within repeat data")
        if split=="train":
            fit=set(prompts)
        else:
            check(not fit.intersection(prompts),"Repeat validation overlap")
        trained.update(prompts)
    external=[p for k in ("new_ordinary","new_repeat","new_absent") for p,y in references[k]]
    check(len(set(external))==384 and not trained.intersection(external),"Sealed exam overlap")
    print("Follow-up",*follow)
    for name in references:
        print(name,*[totals.get((mode,name),"-") for mode in follow])
    legacy=read(root/"satya02-eval/repeat/legacy.json")
    targets=[v for pair in ref_legacy for p,v in pair]
    yes=[s[y]>s[1-y] for y,s in zip(targets,legacy["scores"],strict=True)]
    check(legacy["pairs"]==ref_legacy and sum(a and b for a,b in zip(yes[::2],yes[1::2]))==
          result["legacy"]["both_correct"],"Incorrect repeat legacy score")
    print("All follow-up scores checked. Legacy pairs",result["legacy"]["both_correct"])
    directory=root/"satya02-eval/context"
    window=read(directory/"window.json")
    check(window["weights"]==result["weights"],"Wrong window checkpoint")
    for name,checksum in window["sources"].items():
        check(digest(Path(__file__).with_name(name))==checksum,"Window inputs changed")
    for name,r in window["tests"].items():
        fresh=name in ("indirect","explicit")
        base=directory/(name+"-before.json") if fresh else directory.parent/"repeat"/(name+".json")
        after=directory/(name+".json")
        before_rows=read(base)
        updated=read(after if after.exists() else base)
        check([(a["label"],a["question"]) for a in updated]==
              [(a["label"],a["question"]) for a in before_rows],"Text changed in window repair")
        for key,items in (("before",before_rows),("after",updated)):
            score=r[key]
            flags=[]
            for it in items:
                v=it["logits"]
                pred=LABELS[v.index(max(v))] if v.count(max(v))==1 else "tie"
                check(pred==it["prediction"],"Wrong window decision")
                flags.append(pred==it["label"])
            size=score["size"]
            check(sum(flags)==score["correct"] and
                  sum(all(flags[i:i+size]) for i in range(0,len(flags),size))==score["whole"],
                  "Wrong window score")
    for path in (directory.parent/"old",directory):
        a,b=(read(path/f"{name}.json") for name in ("original160","renamed"))
        check(all((x["id"],x["label"])==(y["id"],y["label"]) for x,y in zip(a,b,strict=True)),
              "Rename mismatch")
        print(path.name,"changed",sum(x["prediction"]!=y["prediction"] for x,y in zip(a,b)),
              "eight correct",sum(all(r["label"]==r["prediction"] for r in a[i:i+4]+b[i:i+4])
                                    for i in range(0,len(a),4)))


if __name__=="__main__":
    verify(Path(sys.argv[1]))
