"""Local, single-device from-scratch pretraining with validation-only model selection."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import importlib.metadata
import json
import math
from pathlib import Path
import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten, tree_unflatten
import numpy as np

from model import Config, Satya


def log_json(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def tokens(path, name):
    raw = (path / f"{name}.bin").read_bytes()
    manifest = json.loads((path / "manifest.json").read_text())
    if sha256(raw).hexdigest() != manifest["splits"][name]["sha256"]:
        raise ValueError(f"Unverified {name} data")
    return np.frombuffer(raw, dtype="<u2")


def loss_on_model(net, values):
    return nn.losses.cross_entropy(net(values[:, :-1]), values[:, 1:], reduction="mean")


def measure(net, stream, batch):
    # Score every token except the initial separator, including the final short block.
    net.eval()
    total = 0.0
    hits = 0
    stride = net.context * batch
    for start in range(0, len(stream) - 1, stride):
        raw = stream[start:start + stride + 1]
        count = len(raw) - 1
        packed = np.pad(raw, (0, stride - count))
        x = mx.array(packed[:-1].reshape(batch, net.context))
        y = mx.array(packed[1:].reshape(batch, net.context))
        logits = net(x)
        losses = nn.losses.cross_entropy(logits, y, reduction="none")
        subtotal = losses.reshape(-1)[:count].sum()
        correct = (mx.argmax(logits, axis=-1) == y).reshape(-1)[:count].sum()
        mx.eval(subtotal, correct)
        total += float(subtotal.item())
        hits += int(correct.item())
    n = len(stream) - 1
    return {"targets": n, "loss": total / n, "ppl": math.exp(total / n), "top1": hits / n}


def checkpoint(path, net, opt, stats):
    # A single atomic snapshot keeps weights, optimizer and the training position together.
    arrays = dict(tree_flatten({"net": net.parameters(), "opt": opt.state}))
    tmp = path.with_suffix(".tmp.safetensors")
    mx.save_safetensors(str(tmp), arrays, metadata={"progress": json.dumps(stats)})
    tmp.replace(path)


def record(folder, entry):
    with (folder / "history.jsonl").open("a") as f:
        line = json.dumps(entry, allow_nan=False)
        f.write(line + "\n")
        print(line, flush=True)


def train(folder, epochs, batch, seed, resume):
    data = folder / "data"
    meta = json.loads((data / "manifest.json").read_text())
    cfg = Config(vocab=meta["tokenizer"]["size"])
    train_stream = tokens(data, "train")
    valid = tokens(data, "valid")
    blocks = (len(train_stream) - 1) // cfg.context
    per_epoch = blocks // batch
    steps = per_epoch * epochs
    if not steps:
        raise ValueError("Training data must cover at least one batch")
    mx.random.seed(seed)
    net = Satya(cfg)
    mx.eval(net.parameters())
    count = sum(v.size for _, v in tree_flatten(net.parameters()))
    schedule = {"epochs": epochs, "batch": batch, "seed": seed, "peak_lr": 0.0006, "steps": steps,
                "train_sha256": meta["splits"]["train"]["sha256"],
                "valid_sha256": meta["splits"]["valid"]["sha256"],
                "tokenizer_sha256": meta["tokenizer"]["sha256"]}
    config = {"model": asdict(cfg), "parameters": count, "training": schedule,
              "init": "random", "device": mx.device_info()["device_name"],
              "versions": {pkg: importlib.metadata.version(pkg) for pkg in ("mlx", "numpy", "tokenizers")}}
    statefile = folder / "resume.safetensors"
    opt = optim.AdamW(learning_rate=schedule["peak_lr"], betas=(0.9, 0.95),
                      bias_correction=True, weight_decay=0.1)
    progress = {"step": 0, "best_loss": 1e9, "best_step": 0}
    if resume:
        if config != json.loads((folder / "config.json").read_text()):
            raise ValueError("Settings changed since the saved run")
        arrays, metadata = mx.load(str(statefile), return_metadata=True)
        state = tree_unflatten(list(arrays.items()))
        net.update(state["net"], strict=True)
        opt.state = state["opt"]
        progress = json.loads(metadata["progress"])
        if int(opt.state["step"].item()) != progress["step"]:
            raise ValueError("Inconsistent optimizer step")
    else:
        if (folder / "config.json").exists():
            raise ValueError("Use --resume or a new dataset folder")
        log_json(folder / "config.json", config)
        print(json.dumps(config), flush=True)
        initial = measure(net, valid, batch)
        record(folder, {"step": 0, "valid": initial})
        checkpoint(statefile, net, opt, progress)

    grad = nn.value_and_grad(net, loss_on_model)
    warmup = min(100, max(1, steps // 10))
    started = time.monotonic()
    start_step = progress["step"]
    train_loss = []
    for epoch in range(start_step // per_epoch, epochs):
        order = np.random.default_rng(seed + epoch).permutation(blocks)
        for within in range(per_epoch):
            step = epoch * per_epoch + within + 1
            if step <= start_step:
                continue
            net.train()
            indices = order[within * batch:(within + 1) * batch] * cfg.context
            values = mx.array(train_stream[indices[:, None] + np.arange(cfg.context + 1)])
            ratio = max(0, step - warmup) / max(1, steps - warmup)
            lr = schedule["peak_lr"] * min(1, step / warmup) * (0.55 + 0.45 * math.cos(math.pi * ratio))
            opt.learning_rate = lr
            loss, gradients = grad(net, values)
            gradients, norm = optim.clip_grad_norm(gradients, 1.0)
            opt.update(net, gradients)
            mx.eval(net.parameters(), opt.state, loss, norm)
            value = float(loss.item())
            if not math.isfinite(value) or not math.isfinite(float(norm.item())):
                raise ArithmeticError(f"Non-finite loss or gradient at {step}")
            train_loss.append(value)
            check = step % 250 == 0 or step % per_epoch == 0
            if step % 50 == 0 or step == 1 or check:
                elapsed = time.monotonic() - started
                entry = {"step": step, "train_loss": sum(train_loss) / len(train_loss), "lr": lr,
                         "targets": step * batch * cfg.context, "elapsed": round(elapsed, 2),
                         "tokens_per_second": round((step - start_step) * batch * cfg.context / elapsed)}
                train_loss.clear()
                if check:
                    entry["valid"] = measure(net, valid, batch)
                    if entry["valid"]["loss"] < progress["best_loss"]:
                        progress.update(best_loss=entry["valid"]["loss"], best_step=step)
                        tmp = folder / "new-model.safetensors"
                        net.save_weights(str(tmp))
                        tmp.replace(folder / "model.safetensors")
                    progress["step"] = step
                    checkpoint(statefile, net, opt, progress)
                    log_json(folder / "progress.json", progress)
                record(folder, entry)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    train(args.folder, args.epochs, args.batch, args.seed, args.resume)
