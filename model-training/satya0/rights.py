"""A controlled role-binding experiment. All rules here are invented, not statutes."""
import argparse
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import random
import shutil

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from tokenizers import Tokenizer

from model import Config, Satya, load_model
from train import log_json, record

TRAIN_ROLES = "broker dealer judge court agency owner company bank board officer client attorney member employer employee trustee creditor debtor operator provider carrier consumer agent partner applicant claimant recipient manager".split()
VALID_ROLES = "manufacturer custodian party merchant student resident producer administrator".split()
TEST_ROLES = "buyer seller tenant customer auditor sponsor borrower supplier contractor director".split()
ACTIONS = ["file a report", "request a hearing", "inspect the record", "amend the notice", "seek review"]
NEW_ACTIONS = ["read the register", "obtain a copy", "submit the appeal", "withdraw the application"]
PATTERNS = (
    "Only the {holder} may {act}. The {actor} asks to {act}. The request is",
    "The {holder} alone may {act}. An application by the {actor} to {act} is",
    "The right to {act} belongs only to the {holder}. The request to {act} by the {actor} is",
    "The {holder} has the sole right to {act}. Under this rule a request by the {actor} is",
)
TRANSFER = (
    "No one except the {holder} is permitted to {act}. If the {actor} applies, the application is",
    "The rule reserves permission to {act} exclusively to the {holder}. A submission from the {actor} is",
)
OPTIONS = (" denied", " granted")


def groups(roles, patterns, actions, size, seed):
    # Each group has both role assignments and their reversals. Neither the role
    # frequency nor the action, pattern or position independently predicts the label.
    universe = list(itertools.product(itertools.combinations(roles, 2), patterns, actions))
    selected = random.Random(seed).sample(universe, size)
    return [
        [(pattern.format(holder=holder, actor=actor, act=act), int(holder == actor))
         for actor in pair for holder in pair]
        for pair, pattern, act in selected
    ]


def make_data():
    if set(TRAIN_ROLES) & set(TEST_ROLES + VALID_ROLES) or set(TEST_ROLES) & set(VALID_ROLES):
        raise ValueError("Role overlap")
    return {
        "train": groups(TRAIN_ROLES, PATTERNS, ACTIONS, 2048, 110),
        "valid": groups(VALID_ROLES, PATTERNS, ACTIONS, 128, 111),
        "new_roles": groups(TEST_ROLES, PATTERNS, ACTIONS, 128, 112),
        "new_wording": groups(TRAIN_ROLES, TRANSFER, NEW_ACTIONS, 128, 113),
        "new_both": groups(TEST_ROLES, TRANSFER, NEW_ACTIONS, 128, 114),
    }


def pack(rows, tokenizer):
    texts = [prompt for group in rows for prompt, label in group]
    labels = [label for group in rows for prompt, label in group]
    tokens = [entry.ids for entry in tokenizer.encode_batch(texts)]
    lengths = np.array(list(map(len, tokens)))
    # The score is read just before padding, never after it.
    padded = np.zeros((len(texts), max(lengths)), dtype=np.int32)
    for i, seq in enumerate(tokens):
        padded[i, :len(seq)] = seq
    return padded, lengths.astype(np.int32) - 1, np.array(labels, dtype=np.int32)


def logits_for(net, x, positions, options):
    hidden = net.representations(x)
    final = hidden[mx.arange(x.shape[0]), positions]
    return final.astype(mx.bfloat16) @ net.embedding[options].astype(mx.bfloat16).T


def objective(net, x, positions, labels, options):
    logits = logits_for(net, x, positions, options).astype(mx.float32)
    return nn.losses.cross_entropy(logits, labels, reduction="mean")


def assess(net, data, options):
    net.eval()
    x, positions, labels = data
    scores = []
    for i in range(0, len(x), 32):
        logits = logits_for(net, mx.array(x[i:i+32]), mx.array(positions[i:i+32]), options)
        scores.extend(logits.astype(mx.float32).tolist())
    scores = np.array(scores)
    if not np.all(np.isfinite(scores)):
        raise ValueError("Non-finite output")
    guess = scores.argmax(axis=1)
    ties = scores[:, 0] == scores[:, 1]
    correct = (guess == labels) & ~ties
    both = correct.reshape(-1, 2).all(axis=1)
    loss = np.logaddexp(scores[:, 0], scores[:, 1]) - scores[np.arange(len(scores)), labels]
    report = {"n": len(correct), "correct": int(correct.sum()), "accuracy": float(correct.mean()),
              "pairs": len(both), "both_correct": int(both.sum()), "ties": int(ties.sum()),
              "pair_accuracy": float(both.mean()), "loss": float(loss.mean())}
    return report, scores.tolist()


def run(base, destination, seed=24):
    config = json.loads((base / "config.json").read_text())
    destination.mkdir(exist_ok=False)
    tokenizer = Tokenizer.from_file(str(base / "data/tokenizer.json"))
    choices = [tokenizer.encode(t).ids for t in OPTIONS]
    if any(len(sequence) != 1 for sequence in choices):
        raise ValueError("Each option must be one token")
    options = mx.array([sequence[0] for sequence in choices])
    groups_by_split = make_data()
    prepared = {name: pack(rows, tokenizer) for name, rows in groups_by_split.items()}
    meta = {"seed": seed, "epochs": 3, "lr": 0.00015, "batch_size": 32,
            "kind": "synthetic closed-choice role binding", "options": OPTIONS,
            "parent_sha256": sha256((base / "model.safetensors").read_bytes()).hexdigest()}
    log_json(destination / "protocol.json", meta)
    log_json(destination / "synthetic.json", groups_by_split)
    final = {}
    for branch in ("pretrained", "random"):
        folder = destination / branch
        folder.mkdir()
        config_copy = {"model": config["model"], "init": branch, "experiment": meta}
        log_json(folder / "config.json", config_copy)
        (folder / "data").mkdir()
        shutil.copyfile(base / "data/tokenizer.json", folder / "data/tokenizer.json")
        mx.random.seed(config["training"]["seed"])
        net = load_model(base) if branch == "pretrained" else Satya(Config(**config["model"]))
        opt = optim.AdamW(learning_rate=meta["lr"], betas=(0.9, 0.95),
                          bias_correction=True, weight_decay=0.05)
        grad = nn.value_and_grad(net, objective)
        x, positions, labels = prepared["train"]
        stats = {}
        for split in ("new_roles", "new_wording", "new_both"):
            stats[f"initial_{split}"] = assess(net, prepared[split], options)[0]
        rng = np.random.default_rng(seed)
        best = math.inf
        for epoch in range(meta["epochs"]):
            net.train()
            order = rng.permutation(len(labels)).reshape(-1, meta["batch_size"])
            for step, index in enumerate(order, 1):
                loss, gradients = grad(net, mx.array(x[index]), mx.array(positions[index]),
                                       mx.array(labels[index]), options)
                clipped, _ = optim.clip_grad_norm(gradients, 1.0)
                opt.update(net, clipped)
                mx.eval(net.parameters(), opt.state, loss)
                if not math.isfinite(float(loss.item())):
                    raise ArithmeticError("Non-finite loss")
                if step % 128 == 0:
                    record(folder, {"branch": branch, "epoch": epoch + 1, "batch": step,
                                    "train_batch_loss": float(loss.item())})
            valid, _ = assess(net, prepared["valid"], options)
            record(folder, {"branch": branch, "epoch": epoch + 1, "valid": valid})
            if valid["loss"] < best:
                best = valid["loss"]
                stats["best_epoch"] = epoch + 1
                net.save_weights(str(folder / "model.safetensors"))
        net = load_model(folder)
        for split in ("new_roles", "new_wording", "new_both"):
            stats[split], scores = assess(net, prepared[split], options)
            log_json(folder / f"{split}-scores.json", scores)
        final[branch] = stats
        log_json(destination / "metrics.json", final)
        print(branch, {k: stats[k]["both_correct"] for k in ("new_roles", "new_wording", "new_both")},
              flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    run(args.base, args.destination)
