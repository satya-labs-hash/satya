"""Independent CPU recount of the six saved fine-tuning controls. No model inference."""
from collections import Counter
import json
import math
import sys
from pathlib import Path

import numpy as np

from cases01 import LABELS, digest
from check01 import check, read

ROOT = Path(sys.argv[1]) if __name__ == "__main__" and len(sys.argv)>1 else Path(__file__).resolve().parents[1] / "runs"
PARENT = ROOT / "satya03c"
OUT = ROOT / "satya04/controls"
SEEDS = (409, 819)
STEPS, HALF, LEVEL = 96, 16, .90
OLD_EXAMS = ("old_renamed", "final_scope_control", "final_law_actor", "final_law_action",
             "old_law", "final_scope_absent", "final_scope_action", "final_scope_incidental")
COMBINED = {"law_final": ("final_law_actor", "final_law_action"),
            "scope_final": ("final_scope_absent", "final_scope_action", "final_scope_incidental")}


def samples(new, split):
    directory = (OUT.parent if new else PARENT) / "data"
    meta = read(directory / ("manifest.json" if new else "manifest01.json"))
    source = directory / (split + ".jsonl")
    check(digest(source) == meta[split]["sha256"], str(source))
    rows = [json.loads(s) for s in source.read_text().splitlines()]
    if new:
        pairs = [(r["passage"] + " " + r["question"], r["label"]) for r in rows]
    else:
        pairs = [pair for r in rows for pair in zip(r["prompt"], r["label"], strict=True)]
    check(Counter(y for _, y in pairs) == meta[split]["labels"], f"Unexpected labels in {source}")
    return pairs


def recount(entries, labels, key):
    check(entries["labels"] == labels, f"{key} labels or ordering changed")
    selected, forced = [], []
    for v, y in zip(entries["logits"], labels, strict=True):
        check(len(v) == 4 and all(map(math.isfinite, v)), f"{key} invalid raw score")
        best = max(v[:3])
        candidate = v[:3].index(best)
        support = 1 / (1 + math.exp(-max(-80, min(80, v[3]))))
        strength = support / sum(math.exp(x - best) for x in v[:3])
        selected.append(candidate if strength >= LEVEL and v[:3].count(best) == 1 else 3)
        forced.append(candidate if y != 3 else None)
    check(selected == entries["predictions"], f"{key} prediction mismatch")
    pairs = list(zip(labels, selected, strict=True))
    stat = dict(total=len(labels), known=len(labels) - labels.count(3), unknown=labels.count(3),
                correct=sum(y == p for y, p in pairs),
                correct_known=sum(y == p != 3 for y, p in pairs),
                wrong_known=sum(y != p and 3 not in (y, p) for y, p in pairs),
                missed=sum(y != 3 and p == 3 for y, p in pairs),
                false_claim=sum(y == 3 and p != 3 for y, p in pairs),
                forced=sum(y == f for y, f in zip(labels, forced, strict=True)))
    check(stat == entries["stats"], f"{key} statistics mismatch")
    stat["refusals"] = selected.count(3)
    stat["missed_with_correct_top"] = sum(p == 3 and y == f for (y, p), f in zip(pairs, forced, strict=True))
    return stat


def measure(scores, gold):
    check(scores.keys() == gold.keys(), "Missing or unexpected exam")
    result = {k: recount(scores[k], labels, k) for k, labels in gold.items()}
    for group, keys in COMBINED.items():
        result[group] = {m: sum(result[k][m] for k in keys) for m in result[keys[0]]}
    return result


def delta(later, earlier):
    return {k: {m: n - earlier[k][m] for m, n in s.items() if m not in ("known", "unknown", "total")}
            for k, s in later.items()}


def main():
    weights = digest(PARENT / "model.safetensors")
    check(weights == read(PARENT / "progress.json")["weights"], "Unexpected parent weights")
    before = read(OUT / "before.json")
    train = {k: samples(k == "new", "train") for k in ("new", "old")}
    exams = {k: samples(k == "new", "valid") for k in train}
    for k in OLD_EXAMS:
        archived = read(PARENT / "eval/second" / (k + ".json"))
        check([r["raw"] for r in archived] == before[k]["logits"], f"{k} parent logits changed")
        exams[k] = [(r["question"], r["label"]) for r in archived]
    gold = {k: [LABELS.index(y) for _, y in rows] for k, rows in exams.items()}
    base = measure(before, gold)
    result = {
        "parent_sha256": weights, "before_sha256": digest(OUT / "before.json"),
        "source_sha256": digest(Path(__file__).with_name("control04.py")),
        "threshold": LEVEL, "steps": STEPS, "batch": HALF * 2,
        "training_pool": {k: len(v) for k, v in train.items()},
        "parent_logits_identical": OLD_EXAMS, "combined_views": COMBINED,
        "before": base, "seeds": {},
        "notes": [
            "new 和 old 为新旧验证集。其余原始题组沿用旧存档。合并视图不计入样本总数。",
            "refusals 含正确拒答，missed 只算有依据却拒答。false_claim 为无依据仍作答。",
            "forced 为已知有依据时三选一答对数，分母是 known。实际推断不能预知材料是否充分。",
            "三种训练每步前 16 题相同，后 16 题分别重复这些新题、取旧题或取另一批新题。不同文本数按完整输入去重。",
            "只核对存档分数、训练索引与父权重标识。实验没有留存六组更新后的独立权重，无法直接重跑推断。两次抽样不能保证效果普遍成立。",
        ],
    }
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        perm = rng.permutation(len(train["new"]))
        count = STEPS * HALF
        schedule = {"new": perm[:count].reshape(STEPS, HALF).tolist(),
                    "distinct": perm[count:2*count].reshape(STEPS, HALF).tolist(),
                    "old": rng.permutation(len(train["old"]))[:count].reshape(STEPS, HALF).tolist()}
        trial = {}
        for mode in ("repeat_new", "mixed", "distinct_new"):
            file = OUT / f"{mode}-{seed}.json"
            run = read(file)
            check((run["parent"], run["seed"], run["mode"], run["threshold"]) ==
                  (weights, seed, mode, LEVEL), f"Unexpected run metadata {file}")
            check(len(run["losses"]) == STEPS and all(map(math.isfinite, run["losses"])), str(file))
            extra = "old" if mode == "mixed" else "new"
            tail = "distinct" if mode == "distinct_new" else extra
            check(run["new_indices"] == schedule["new"] and run["add_indices"] == schedule[tail],
                  f"Batch order mismatch {file}")
            sampled = [train[k][i] for slot, k in (("new_indices", "new"), ("add_indices", extra))
                       for step in run[slot] for i in step]
            prompts = {p for p, y in sampled}
            scores = measure(run["scores"], gold)
            trial[mode] = dict(sha256=digest(file), extra=extra, distinct_prompts=len(prompts),
                               train_labels=Counter(y for _, y in sampled),
                               prompt_overlap={k: sum(q in prompts for q, _ in rows) for k, rows in exams.items()},
                               scores=scores, change_from_before=delta(scores, base))
        trial["matched_new_steps"] = STEPS
        trial["mixed_minus_repeat"] = delta(trial["mixed"]["scores"], trial["repeat_new"]["scores"])
        trial["mixed_minus_distinct"] = delta(trial["mixed"]["scores"], trial["distinct_new"]["scores"])
        result["seeds"][seed] = trial
    target = OUT / "summary.json"
    target.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
    print(f"Verified {len(gold)} exams, {sum(map(len, gold.values()))} answers per run. {target}")


if __name__ == "__main__":
    main()
