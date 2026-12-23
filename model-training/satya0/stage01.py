"""Train one shared Satya-0.1 checkpoint. Selection uses validation examples only."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import shutil
import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_unflatten
import numpy as np
from tokenizers import Tokenizer

from cases01 import LABELS, WORDS, SUFFIX, digest, read_data
from model import load_model
from rights import OPTIONS, logits_for, objective, pack
from train import checkpoint, log_json, loss_on_model, record, tokens


def answer_ids(tokenizer, candidates=WORDS):
    ids = [tokenizer.encode(word).ids for word in candidates]
    if any(len(v) != 1 for v in ids):
        raise ValueError("Each closed choice must be a single token")
    return mx.array([v[0] for v in ids])


def encode(rows, tokenizer):
    pairs = [[(p.strip() + SUFFIX, LABELS.index(label))
              for p, label in zip(row["prompt"], row["label"], strict=True)] for row in rows]
    batch = pack(pairs, tokenizer)
    if batch[0].shape[1] > 256:
        raise ValueError("Truncation would discard evidence")
    return batch


def scores(net, packed, options):
    net.eval()
    x, pos, _ = packed
    output = []
    for i in range(0, len(pos), 32):
        s = logits_for(net, mx.array(x[i:i+32]), mx.array(pos[i:i+32]), options)
        output.extend(s.astype(mx.float32).tolist())
    result = np.array(output)
    if not np.isfinite(result).all():
        raise ArithmeticError("Non-finite candidate scores")
    return result


def metrics(raw, targets):
    predictions = raw.argmax(axis=1)
    tied = (raw == raw.max(axis=1, keepdims=True)).sum(axis=1) > 1
    predictions[tied] = -1
    loss = np.logaddexp.reduce(raw, axis=1) - raw[np.arange(len(targets)), targets]
    correct = predictions == targets
    return {
        "loss": float(loss.mean()), "correct": int(correct.sum()), "n": len(targets),
        "ties": int(tied.sum()), "pairs": len(targets)//2,
        "both_correct": int((correct[0::2] & correct[1::2]).sum()),
    }


def batches(data, rng, size):
    # Group similar lengths to reduce padding while shuffling across tasks.
    pos = data[1]
    indices = rng.permutation(len(pos))
    indices = indices[np.argsort(pos[indices], kind="stable")]
    for block in indices.reshape(-1, size):
        yield block


def fine_tune(root, run, resume=False, parent=None, align=False, repeat=False):
    prior = parent or root / "satya0-rights-v1" / "pretrained"
    tokenizer = Tokenizer.from_file(str(prior / "data/tokenizer.json"))
    data = run / "data"
    options = {"rules": answer_ids(tokenizer), "legacy": answer_ids(tokenizer, OPTIONS)}
    if repeat:
        import repeat02 as match02
        align = True
    elif align:
        import match02
    encoder = match02.encode_marked if align else encode
    sets = {"rules": encoder(read_data(data, "train"), tokenizer),
            "legacy": pack([read_data(data, "binary")], tokenizer)}
    valid = encoder(read_data(data, "valid"), tokenizer)
    text = tokens(root / "satya0-v1/data", "train")
    batch = 32
    epochs = 3
    lr_peak = 0.0001
    seed = 121
    config = {
        "model": json.loads((prior / "config.json").read_text())["model"],
        "parent_sha256": digest(prior / "model.safetensors"),
        "tokenizer_sha256": digest(prior / "data/tokenizer.json"),
        "data_sha256": digest(data / "manifest01.json"),
        "seed": seed, "epochs": epochs, "lr": lr_peak, "batch": batch,
        "labels": dict(zip(LABELS, WORDS)), "selection": "minimum validation cross-entropy",
        "language_replay": "one batch of 4x128 training tokens every eight choice updates",
    }
    if align:
        config["overlap_sha256"] = digest(Path(match02.__file__))
        if repeat:
            config["repeat_init"] = "70% of parent marker"
        else:
            config["marker_seed"] = 502
    net = match02.initialize(prior) if align else load_model(prior)
    mx.random.seed(seed)
    opt = optim.AdamW(learning_rate=lr_peak, betas=(0.9, 0.95), weight_decay=0.03, bias_correction=True)
    grad = nn.value_and_grad(net, objective)
    lm_grad = nn.value_and_grad(net, loss_on_model)
    state = {"epoch": 0, "best": 1e9, "best_epoch": 0, "steps": 0}
    cfg_path = run / "config.json"
    if resume:
        if config != json.loads(cfg_path.read_text()):
            raise ValueError("Training settings, input data, or initial weights changed")
        arrays, extra = mx.load(str(run / "resume.safetensors"), return_metadata=True)
        obj = tree_unflatten(list(arrays.items()))
        net.update(obj["net"], strict=True)
        opt.state = obj["opt"]
        state = json.loads(extra["progress"])
        if int(opt.state["step"].item()) != state["steps"]:
            raise ValueError("Mismatched optimizer step")
    else:
        if cfg_path.exists():
            raise ValueError("Use --resume or a fresh run directory")
        shutil.copyfile(prior / "data/tokenizer.json", data / "tokenizer.json")
        log_json(cfg_path, config)
        reference = metrics(scores(net, valid, options["rules"]), valid[2])
        record(run, {"epoch": 0, "valid": reference})
        checkpoint(run / "resume.safetensors", net, opt, state)

    per_epoch = sum(len(pack_data[1]) for pack_data in sets.values()) // batch
    total = epochs * (per_epoch + per_epoch // 8)
    for epoch in range(state["epoch"] + 1, epochs + 1):
        started = time.monotonic()
        rng = np.random.default_rng(seed + epoch)
        plan = [(kind, ids) for kind, data_set in sets.items() for ids in batches(data_set, rng, batch)]
        rng.shuffle(plan)
        plan = [item for i, task in enumerate(plan, 1)
                for item in ([task, ("lm", None)] if i % 8 == 0 else [task])]
        net.train()
        losses = Counter()
        counts = Counter()
        for kind, ids in plan:
            step = state["steps"] + 1
            decay = 0.55 + 0.45 * math.cos(math.pi * max(0, step-40) / (total-40))
            opt.learning_rate = lr_peak * min(step/40, 1) * decay
            if kind == "lm":
                offsets = rng.integers(0, len(text)-128, size=(4, 1))
                loss, grads = lm_grad(net, mx.array(text[offsets + np.arange(129)]))
            else:
                x, pos, label = sets[kind]
                length = int(pos[ids].max()) + 1
                width = ((length + 15) // 16) * 16
                loss, grads = grad(net, mx.array(x[ids, :width]), mx.array(pos[ids]),
                                   mx.array(label[ids]), options[kind])
            grads, norm = optim.clip_grad_norm(grads, 1.0)
            opt.update(net, grads)
            mx.eval(net.parameters(), opt.state, loss, norm)
            if not math.isfinite(float(loss.item())) or not math.isfinite(float(norm.item())):
                raise ArithmeticError(f"Non-finite value at {step}")
            state["steps"] = step
            losses[kind] += float(loss.item())
            counts[kind] += 1
            if step % 108 == 0:
                record(run, {"epoch": epoch, "step": step, "total": total,
                             "losses": {k: round(v/counts[k], 5) for k,v in losses.items()},
                             "epoch_seconds": round(time.monotonic()-started, 1)})
                losses.clear()
                counts.clear()
        result = metrics(scores(net, valid, options["rules"]), valid[2])
        if result["loss"] < state["best"]:
            state.update(best=result["loss"], best_epoch=epoch)
            temp = run / "candidate.safetensors"
            net.save_weights(str(temp))
            temp.replace(run / "model.safetensors")
        state["epoch"] = epoch
        checkpoint(run / "resume.safetensors", net, opt, state)
        record(run, {"epoch": epoch, "valid": result, "selected": state["best_epoch"]})
        log_json(run / "progress.json", state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--parent", type=Path)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--align", action="store_true")
    flags.add_argument("--repeat", action="store_true")
    parser.add_argument("--cache-mb", type=int, help="Cap reusable MLX buffers on shared machines")
    args = parser.parse_args()
    if args.cache_mb is not None:
        if args.cache_mb < 0:
            parser.error("--cache-mb must be nonnegative")
        mx.set_cache_limit(args.cache_mb * 1024 * 1024)
    fine_tune(args.run.parent, args.run, args.resume, args.parent, args.align, args.repeat)
