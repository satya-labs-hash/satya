"""A fresh exam for frozen models plus a crossed actor and permission test."""
import argparse
from collections import Counter
import json
from pathlib import Path

from tokenizers import Tokenizer

from audit01 import evaluate
from cases01 import LABELS, digest, read_data
import holdout01
from model import load_model
from train import log_json


def crossed():
    """Swap the two actors' rights, query both actors, and test both clause orders."""
    rows = []
    for a, b in (("planner", "architect"), ("surveyor", "engineer"),
                 ("agent", "appraiser"), ("adjuster", "accountant"),
                 ("inspector", "witness"), ("counsel", "notary"),
                 ("applicant", "examiner"), ("porter", "dispatcher")):
        for act in ("amend the estimate", "circulate the transcript",
                    "collect the package", "access the directory"):
            for order in (0, 1):
                for actor in (a, b):
                    pair = {"id": f"cross-{len(rows)}", "category": "cross",
                            "label": [], "prompt": []}
                    for eligible in (a, b):
                        clauses = [f"The {x} {'may' if x == eligible else 'may not'} {act}."
                                   for x in (a, b)]
                        if order:
                            clauses.reverse()
                        pair["prompt"].append(" ".join(clauses) + f" Assess the {actor}'s decision to {act}.")
                        pair["label"].append("permitted" if eligible == actor else "prohibited")
                    rows.append(pair)
    return rows


def run(root):
    v1, v2 = root / "satya01-v1", root / "satya01-v2"
    models = {"prior": root / "satya0-rights-v1/pretrained", "v1": v1, "v2": v2}
    sources = {key: digest(path / "model.safetensors") for key, path in models.items()}
    files = [Path(holdout01.__file__), Path(__file__)]
    if digest(files[0]) != "5f9595cc0e2c60df4bca3d57b95bac9d417d68102a9f60a5b393871d38a97a7b":
        raise ValueError("New exam changed")
    result = {"checkpoints": sources, "label_order": LABELS,
              "sources": {s.name: digest(s) for s in files}}
    tok = models["prior"] / "data/tokenizer.json"
    tokenizer = Tokenizer.from_file(str(tok))
    seen = set()
    for key, branch in (("v1", v1), ("v2", v2)):
        cfg = json.loads((branch / "config.json").read_text())
        progress = json.loads((branch / "progress.json").read_text())
        audit = json.loads((branch / "audit.json").read_text())
        if (progress["epoch"] != cfg["epochs"] or cfg["parent_sha256"] != sources["prior"]
                or cfg["tokenizer_sha256"] != digest(tok) or audit["checkpoint"] != sources[key]
                or digest(branch / "data/manifest01.json") != cfg["data_sha256"]):
            raise ValueError("Unverified run or inconsistent parent")
        for split in ("train", "valid", "test"):
            seen.update(p for row in read_data(branch / "data", split) for p in row["prompt"])
        seen.update(p for p, _ in read_data(branch / "data", "binary"))
        for name in ("independent", "statutes"):
            seen.update(i["question"] for i in json.loads((branch / f"current-{name}.json").read_text()))
    suites = {"fresh": holdout01.cases(), "crossed": crossed()}
    if Counter(r["category"] for r in suites["fresh"]) != {
            name: 12 for name in ("modality", "evidence", "exception", "invariant", "unknown")}:
        raise ValueError("Wrong exam composition")
    for group, rows in suites.items():
        if len({r["id"] for r in rows}) != len(rows):
            raise ValueError("Duplicate row IDs")
        for row in rows:
            if len(row["prompt"]) != 2 or (row["label"][0] == row["label"][1]) != (
                    row["category"] == "invariant"):
                raise ValueError("Invalid pair")
            for p in row["prompt"]:
                if p in seen:
                    raise ValueError("Overlapping inputs")
                seen.add(p)
    for name, path in models.items():
        net = load_model(path)
        result[name] = {}
        for group, rows in suites.items():
            summary, details = evaluate(net, rows, tokenizer)
            if group == "crossed":
                for size in (4, 8):
                    summary[f"all_{size}_correct"] = sum(
                        all(it["label"] == it["prediction"] for it in details[i:i+size])
                        for i in range(0, len(details), size))
                    summary[f"groups_{size}"] = len(details) // size
                # Compare answers for opposite applicants under identical clauses.
                actor_pairs = [(details[i+j], details[i+j+2])
                               for i in range(0, len(details), 4) for j in (0, 1)]
                summary["actor_only"] = {
                    "n": len(actor_pairs),
                    "same_prediction": sum(
                        a["prediction"] == b["prediction"] != "tie" for a, b in actor_pairs),
                    "both_correct": sum(a["prediction"] == a["label"] and b["prediction"] == b["label"]
                                        for a, b in actor_pairs),
                }
            result[name][group] = summary
            log_json(v2 / f"{name}-{group}.json", details)
            print(name, group, summary["correct"], "/", summary["n"], "both",
                  summary["both_correct"], "/", summary["pairs"],
                  "all 4", summary.get("all_4_correct"), flush=True)
    log_json(v2 / "final-holdout.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("runs", type=Path)
    run(parser.parse_args().runs)
