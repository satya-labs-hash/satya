"""Compare a base model and a LoRA checkpoint on held-out reviews."""

import argparse
from collections import Counter
import json
from pathlib import Path
import statistics

import mlx.core as mx
from mlx_lm import load


def read_rows(path):
    with path.open(encoding="utf-8") as stream:
        return list(map(json.loads, stream))


def score(model_path, adapter, reviews, sources, *, omit_excerpt=False):
    model, tokenizer = load(str(model_path), adapter_path=str(adapter) if adapter else None)
    model.eval()
    label_ids = [tokenizer.encode(label, add_special_tokens=False) for label in ("0", "1")]
    if any(len(ids) != 1 for ids in label_ids):
        raise ValueError("The evaluation expects each answer label to be one token")
    label_tokens = mx.array([ids[0] for ids in label_ids])
    predictions = []
    for index, (review, source) in enumerate(zip(reviews, sources, strict=True), 1):
        context = review["messages"][:-1]
        if omit_excerpt:
            excerpt, separator, claim = context[-1]["content"].rpartition("\nReported issue (")
            if not separator or not excerpt:
                raise ValueError("Cannot identify the excerpt in the stored example")
            context = [context[0], {"role": "user", "content": "Reported issue (" + claim}]
        prompt = tokenizer.apply_chat_template(context, add_generation_prompt=True, tokenize=False)
        tokens = tokenizer.encode(prompt, add_special_tokens=False)
        logits = model(mx.array([tokens]))[0, -1, label_tokens].astype(mx.float32)
        p = float(mx.softmax(logits)[1].item())
        predictions.append({
            **source, "predicted": "1" if p >= 0.5 else "0", "p_confirmed": p,
        })
        if index % 50 == 0:
            print(f"{adapter or 'base'}: evaluated {index}/{len(reviews)}", flush=True)
    return predictions


def metrics(predictions):
    counts = Counter((row["label"], row["predicted"]) for row in predictions)
    tn, fp, fn, tp = (counts[pair] for pair in (("0", "0"), ("0", "1"), ("1", "0"), ("1", "1")))
    return {
        "n": len(predictions), "accuracy": (tp + tn) / len(predictions),
        "confirmed_recall": tp / (tp + fn), "rejected_recall": tn / (tn + fp),
        "brier_score": statistics.mean((row["p_confirmed"] - int(row["label"])) ** 2 for row in predictions),
        "confusion": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("adapter", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    reviews = read_rows(args.data / "test.jsonl")
    sources = read_rows(args.data / "test.sources.jsonl")
    train_sources = read_rows(args.data / "train.sources.jsonl")
    priors = Counter((row["kind"], row["label"]) for row in train_sources)
    args.out.mkdir(parents=True, exist_ok=True)
    prior_rows = []
    for source in sources:
        negative, positive = (priors[source["kind"], label] for label in ("0", "1"))
        p = (positive + 1) / (positive + negative + 2)
        prior_rows.append({**source, "predicted": "1" if p >= 0.5 else "0", "p_confirmed": p})
    results = {"issue_type_prior": metrics(prior_rows)}
    by_model = {}
    for name, adapter in (
        ("base", None), ("adapter", args.adapter), ("adapter_without_excerpt", args.adapter),
    ):
        rows = score(args.model, adapter, reviews, sources, omit_excerpt=name == "adapter_without_excerpt")
        by_model[name] = rows
        results[name] = metrics(rows)
        with (args.out / f"{name}.jsonl").open("w", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    results["paired"] = dict(Counter(
        ("base_correct" if base["predicted"] == base["label"] else "base_wrong")
        + "_and_"
        + ("adapter_correct" if adapter["predicted"] == adapter["label"] else "adapter_wrong")
        for base, adapter in zip(by_model["base"], by_model["adapter"], strict=True)
    ))
    report = json.dumps(results, indent=2) + "\n"
    (args.out / "metrics.json").write_text(report)
    print(report, flush=True)


if __name__ == "__main__":
    main()
