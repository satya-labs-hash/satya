"""Compare fixed weights on a second, unseen actor test and preserve prior controls."""
from pathlib import Path
import random
import sys

from tokenizers import Tokenizer

import actor_holdout01
from audit01 import evaluate
from cases01 import LABELS, digest, read_data
from check01 import check, read
from final01 import crossed
import holdout01
from model import load_model
from train import log_json


def evaluate_groups(items):
    if len(items) % 4:
        raise ValueError("Incomplete four-question group")
    groups = [items[i:i+4] for i in range(0, len(items), 4)]
    for group in groups:
        labels = [i["label"] for i in group]
        if not (labels[0] == labels[3] != labels[2] == labels[1]
                and set(labels) == {"permitted", "prohibited"}):
            raise ValueError("Each group must cover all four assignments")
    return {
        "groups_4": len(groups),
        "all_4_correct": sum(all(i["label"] == i["prediction"] for i in g) for g in groups),
        "applicant_pairs": 2 * len(groups),
        "same_prediction_for_opposite_applicants": sum(
            g[i]["prediction"] == g[i+1]["prediction"] != "tie" for g in groups for i in (0,2)),
        "rights_swap_both_correct": sum(
            all(g[j]["prediction"] == g[j]["label"] for j in (i, i+2))
            for g in groups for i in (0,1)),
    }


def run(root):
    v1, v2, v3 = [root / f"satya01-v{i}" for i in range(1,4)]
    models = {"prior": root / "satya0-rights-v1/pretrained", "v1": v1, "v2": v2, "v3": v3}
    previous = read(v2 / "final-holdout.json")
    audit = read(v3 / "audit.json")
    hashes = {k: digest(v / "model.safetensors") for k,v in models.items()}
    check({k: hashes[k] for k in previous["checkpoints"]} == previous["checkpoints"], "Model changed")
    check(hashes["v3"] == audit["checkpoint"], "Third model differs")
    check(read(v3 / "config.json")["parent_sha256"] == hashes["v1"], "Wrong initialization")
    sources = {p.name: digest(p) for p in (Path(__file__), Path(actor_holdout01.__file__),
                                           Path(holdout01.__file__), Path(__file__).with_name("final01.py"))}
    check(sources["actor_holdout01.py"] == "b344982f703d3909cb4db4bd9a20003d7dfcf855ff33cfe5391b628ff14eb231",
          "Actor exam changed")
    check(all(sources[k] == v for k,v in previous["sources"].items()), "Original test changed")
    tokenizer = Tokenizer.from_file(str(v3 / "data/tokenizer.json"))
    seen = set()
    for branch in (v1, v2, v3):
        for split in ("train", "valid", "test"):
            seen.update(p for r in read_data(branch / "data", split) for p in r["prompt"])
        seen.update(p for p, _ in read_data(branch / "data", "binary"))
    for group in ("statutes", "independent"):
        seen.update(r["question"] for r in read(v1 / f"current-{group}.json"))
    suites = {"fresh": holdout01.cases(), "crossed": crossed(), "actors": actor_holdout01.cases()}
    for rows in suites.values():
        prompts = [p for row in rows for p in row["prompt"]]
        check(len(set(prompts)) == 2*len(rows) and not seen.intersection(prompts), "Input overlap")
        seen.update(prompts)
    # Diagnostic only: identical wording styles with seen and unseen combinations.
    for split in ("train", "valid"):
        rows = [r for r in read_data(v3 / "data", split) if r["category"] == "actors"]
        groups = [rows[j:j+2] for j in range(0, len(rows), 2)]
        sample = random.Random(317).sample(groups, 160) if split == "train" else groups
        suites[f"actors_{split}"] = [r for group in sample for r in group]
    result = {"checkpoints": hashes, "label_order": LABELS, "sources": sources}
    for name, path in models.items():
        net = load_model(path)
        result[name] = {}
        for test, rows in suites.items():
            if test != "actors" and name != "v3":
                continue
            summary, details = evaluate(net, rows, tokenizer)
            if test.startswith("actors"):
                summary.update(evaluate_groups(details))
            elif test == "crossed":
                # Original crossed exam uses actor as the outer loop within each group.
                ordered = [details[i+j] for i in range(0, len(details), 4) for j in (0,2,1,3)]
                summary.update(evaluate_groups(ordered))
            result[name][test] = summary
            log_json(v3 / f"{name}-{test}.json", details)
            print(name, test, summary["correct"], "/", summary["n"], "both",
                  summary["both_correct"], "/", summary["pairs"],
                  "all four", summary.get("all_4_correct"), flush=True)
    log_json(v3 / "actors-final.json", result)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
