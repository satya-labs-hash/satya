"""Evaluate saved Satya checkpoints on frozen unseen tasks and export item-level decisions."""
import argparse
from collections import Counter
import json
from pathlib import Path

from tokenizers import Tokenizer

import blind01
import statutory01
from cases01 import LABELS, digest, read_data
from model import load_model
from stage01 import answer_ids, encode, scores
from train import log_json


def grade(items, predictions, paired):
    answers = [x["label"] for x in items]
    correct = [a == p for a, p in zip(answers, predictions, strict=True)]
    result = {
        "correct": sum(correct), "n": len(correct),
        "confusion": {a: dict(Counter(p for label, p in zip(answers, predictions) if label == a))
                      for a in LABELS},
    }
    if paired:
        result["pairs"] = len(items) // 2
        result["both_correct"] = sum(x and y for x, y in zip(correct[::2], correct[1::2], strict=True))
        result["changed"] = sum(
            x != y and "tie" not in (x, y)
            for x, y in zip(predictions[::2], predictions[1::2], strict=True)
        )
    return result


def evaluate(net, rows, tokenizer, paired=True):
    packed = encode(rows, tokenizer)
    raw = scores(net, packed, answer_ids(tokenizer))
    predictions = [LABELS[int(x.argmax())] if (x == x.max()).sum() == 1 else "tie" for x in raw]
    items = []
    for row in rows:
        for prompt, answer in zip(row["prompt"], row["label"], strict=True):
            i = len(items)
            items.append({"id": row["id"], "question": prompt, "category": row["category"],
                          "label": answer, "prediction": predictions[i], "logits": raw[i].tolist()})
    summary = grade(items, predictions, paired)
    if paired:
        summary["categories"] = {}
        for category in sorted({r["category"] for r in rows}):
            subset = [it for it in items if it["category"] == category]
            summary["categories"][category] = grade(subset, [it["prediction"] for it in subset], True)
    return summary, items


def run(folder, parent=None):
    prior = parent or folder.parent / "satya0-rights-v1/pretrained"
    base = folder.parent / "satya0-v1/data"
    cfg = json.loads((folder / "config.json").read_text())
    state = json.loads((folder / "progress.json").read_text())
    if state["epoch"] != cfg["epochs"] or digest(prior / "model.safetensors") != cfg["parent_sha256"]:
        raise ValueError("Expected the completed run and the original parent model")
    tokenizer = Tokenizer.from_file(str(folder / "data/tokenizer.json"))
    for model in (prior, folder):
        if digest(model / "data/tokenizer.json") != cfg["tokenizer_sha256"]:
            raise ValueError("Tokenizers differ")
    held = statutory01.cases(base / "test.jsonl")
    for split in ("train", "valid"):
        material = (base / f"{split}.jsonl").read_text().casefold()
        if any(item["quote"].casefold() in material for item in held):
            raise ValueError("Verbatim quote overlap")
    suites = {"generated": read_data(folder / "data", "test"), "independent": blind01.cases()}
    for name, omit in (("statutes", False), ("without_quote", True)):
        suites[name] = []
        for item in held:
            text = item["prompt"]
            if omit:
                text = text.replace(item["quote"], "[omitted]")
            suites[name].append({"id": item["id"], "category": item["section"],
                                "prompt": [text], "label": [item["label"]]})
    training = read_data(folder / "data", "train")
    seen = {text for row in training for text in row["prompt"]}
    seen.update(p for p, answer in read_data(folder / "data", "binary"))
    for suite in [read_data(folder / "data", "valid"), *suites.values()]:
        prompts = [p for row in suite for p in row["prompt"]]
        if len(set(prompts)) != len(prompts) or seen.intersection(prompts):
            raise ValueError("Duplicate or cross-split prompt")
        seen.update(prompts)
    result = {"checkpoint": digest(folder / "model.safetensors"), "label_order": LABELS,
              "selected_epoch": state["best_epoch"],
              "checksums": {p: digest(Path(__file__).with_name(p))
                            for p in ("blind01.py", "statutory01.py", "cases01.py")}}
    for name, path in (("prior", prior), ("current", folder)):
        net = load_model(path)
        result[name] = {}
        for group, rows in suites.items():
            summary, details = evaluate(net, rows, tokenizer, paired=group in ("generated", "independent"))
            result[name][group] = summary
            log_json(folder / f"{name}-{group}.json", details)
            print(name, group, summary["correct"], "/", summary["n"],
                  "pairs", summary.get("both_correct"), "/", summary.get("pairs"), flush=True)
    log_json(folder / "audit.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("--parent", type=Path)
    args = parser.parse_args()
    run(args.run, args.parent)
