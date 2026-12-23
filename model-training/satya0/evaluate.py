"""Report held-out language modeling and paired rule diagnostics separately."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import mlx.core as mx
import numpy as np
from tokenizers import Tokenizer

from model import Config, Satya, load_model
from probes import run
from train import log_json, measure, tokens


def bigram(train, test, vocab):
    # Interpolate counts following a token with the overall token frequencies.
    train = train.astype(np.int64)
    test = test.astype(np.int64)
    counts = np.bincount(train[:-1], minlength=vocab)
    freq = (np.bincount(train[1:], minlength=vocab) + 1) / (len(train) - 1 + vocab)
    keys, values = np.unique(train[:-1] * vocab + train[1:], return_counts=True)
    observed = dict(zip(keys, values))
    joint = np.array([observed.get(pair, 0) for pair in test[:-1] * vocab + test[1:]])
    probs = (joint + 10.0 * freq[test[1:]]) / (counts[test[:-1]] + 10.0)
    loss = float(-np.log(probs).mean())
    return {"targets": len(probs), "loss": loss, "ppl": float(np.exp(loss))}


def completion_score(net, tokenizer, prompt, completion):
    context = tokenizer.encode(prompt).ids
    suffix = tokenizer.encode(completion).ids
    if context + suffix != tokenizer.encode(prompt + completion).ids:
        raise ValueError("Candidate extends a token in the prompt")
    if len(context) + len(suffix) - 1 > net.context:
        raise ValueError("Context too long")
    output = net(mx.array([(context + suffix)[:-1]]))[0, len(context) - 1:]
    log_probs = output - mx.logsumexp(output, axis=-1, keepdims=True)
    return float(mx.take_along_axis(log_probs, mx.array(suffix)[:, None], axis=-1).sum().item())


def modal_words(net, tokenizer, train, test):
    # Exact cloze completion on held-out statutory text. The task is wording, not validity.
    words = [" shall", " may"]
    ids = [tokenizer.encode(w).ids for w in words]
    if any(len(row) != 1 for row in ids):
        raise ValueError("Expected single-token modal verbs")
    choices = [row[0] for row in ids]
    occurrences = np.where(np.isin(test, choices))[0]
    positions = occurrences[occurrences >= 64]
    counts = Counter()
    for start in range(0, len(positions), 32):
        block = positions[start:start + 32]
        x = mx.array(test[block[:, None] + np.arange(-64, 0)])
        logits = net(x)[:, -1, :]
        predictions = mx.argmax(logits[:, mx.array(choices)], axis=-1).tolist()
        for index, prediction in zip(block, predictions, strict=True):
            actual = choices.index(test[index])
            counts[words[actual].strip(), words[prediction].strip()] += 1
    majority = int(np.argmax([(train == c).sum() for c in choices]))
    correct = sum(n for (actual, guess), n in counts.items() if actual == guess)
    return {"n": len(positions), "correct": correct, "accuracy": correct / len(positions),
            "train_majority": words[majority].strip(),
            "majority_correct": int((test[positions] == choices[majority]).sum()),
            "outcomes": {f"{a}_predicted_{b}": n for (a, b), n in counts.items()}}


def verify_corpus(data):
    sets = []
    for split in ("train", "valid", "test"):
        rows = [json.loads(line) for line in (data / f"{split}.jsonl").read_text().splitlines()]
        sets.append({field: {r[field] for r in rows} for field in ("chapter", "section", "digest")})
    for i, left in enumerate(sets):
        for right in sets[i + 1:]:
            for key in left:
                if left[key] & right[key]:
                    raise ValueError(f"Overlap in {key}")


def evaluate(folder):
    data = folder / "data"
    verify_corpus(data)
    settings = json.loads((folder / "config.json").read_text())
    progress = json.loads((folder / "progress.json").read_text())
    if progress["step"] != settings["training"]["steps"]:
        raise ValueError("Training is still in progress")
    tokenizer = Tokenizer.from_file(str(data / "tokenizer.json"))
    if sha256((data / "tokenizer.json").read_bytes()).hexdigest() != settings["training"]["tokenizer_sha256"]:
        raise ValueError("Unexpected tokenizer")
    train, test = tokens(data, "train"), tokens(data, "test")
    config = Config(**settings["model"])
    stats = {"checkpoint_step": progress["best_step"],
             "weights_sha256": sha256((folder / "model.safetensors").read_bytes()).hexdigest(),
             "bigram": bigram(train, test, config.vocab)}
    mx.random.seed(settings["training"]["seed"])
    random_model = Satya(config)
    trained = load_model(folder)
    for name, net in [("random", random_model), ("satya0", trained)]:
        stats[name] = measure(net, test, settings["training"]["batch"])
        probes = run(lambda prompt, answer: completion_score(net, tokenizer, prompt, answer))
        log_json(folder / f"probes-{name}.json", probes)
        stats[name]["paired"] = probes["summary"]
    stats["heldout_modals"] = modal_words(trained, tokenizer, train, test)

    # A suffix change must not change logits for earlier positions.
    first = test[:128].copy()
    second = first.copy()
    second[64:] = test[128:192]
    outputs = trained(mx.array(np.stack((first, second))))
    difference = float(mx.max(mx.abs(outputs[0, :64] - outputs[1, :64])).item())
    if difference > 1e-5:
        raise AssertionError("Future tokens affected earlier logits")
    stats["causal_prefix_delta"] = difference
    log_json(folder / "metrics.json", stats)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    evaluate(parser.parse_args().folder)
