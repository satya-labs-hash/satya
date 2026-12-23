"""Recount final scores and verify file identities without loading the GPU."""
from collections import Counter
import json
from pathlib import Path
import sys

from cases01 import LABELS, digest, read_data


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(p):
    return json.loads(p.read_text())


def recount(path, recorded):
    rows = read(path)
    check(len(rows) == recorded["n"], str(path))
    flags = []
    for row in rows:
        scores = row["logits"]
        top = max(scores)
        actual = LABELS[scores.index(top)] if scores.count(top) == 1 else "tie"
        check(actual == row["prediction"], "Incorrect answer decoded")
        flags.append(row["label"] == actual)
    check(sum(flags) == recorded["correct"], "Wrong question count")
    if "pairs" in recorded:
        for i in range(0, len(rows), 2):
            check(rows[i]["id"] == rows[i+1]["id"], "Broken pair")
        check(sum(map(all, zip(flags[::2], flags[1::2]))) == recorded["both_correct"],
              "Wrong pair count")
        for category, sub in recorded["categories"].items():
            f = [v for v, r in zip(flags, rows) if r["category"] == category]
            check(sum(map(all, zip(f[::2], f[1::2]))) == sub["both_correct"],
                  "Wrong category count")
        if "all_4_correct" in recorded:
            for k in (4, 8):
                if f"all_{k}_correct" not in recorded:
                    continue
                check(sum(all(flags[i:i+k]) for i in range(0, len(flags), k))
                      == recorded[f"all_{k}_correct"], "Wrong actor group count")
    return [(r["question"], r["label"]) for r in rows]


def main(root):
    v2 = root / "satya01-v2"
    result = read(v2 / "final-holdout.json")
    prompts = {}
    for file, expected in result["sources"].items():
        check(digest(Path(__file__).with_name(file)) == expected, "Exam definition changed")
    for name in ("prior", "v1", "v2"):
        run = root / ("satya0-rights-v1/pretrained" if name == "prior" else "satya01-" + name)
        checksum = digest(run / "model.safetensors")
        check(checksum == result["checkpoints"][name], "Checkpoint changed")
        for group in ("fresh", "crossed"):
            items = recount(v2 / f"{name}-{group}.json", result[name][group])
            check(prompts.setdefault(group, items) == items, "Exam changed")
        if name == "prior":
            continue
        audit = read(run / "audit.json")
        regression = read(run / "regression.json")
        check(regression["baseline_checks_passed"], "Baseline mismatch")
        check(checksum == audit["checkpoint"] == regression["weights_sha256"]["current"],
              "Inconsistent evaluation checkpoints")
        for split in ("train", "valid", "binary", "test"):
            rows = read_data(run / "data", split)
            if split == "train":
                print(name, "training pairs", len(rows), Counter(x for r in rows for x in r["label"]))
        for key in ("prior", "current"):
            for group, summary in audit[key].items():
                items = recount(run / f"{key}-{group}.json", summary)
                check(prompts.setdefault(group, items) == items, "Audit question changed")
        print(name, "results verified")
    v3 = root / "satya01-v3"
    if v3.exists():
        additional = read(v3 / "actors-final.json")
        for file, expected in additional["sources"].items():
            check(digest(Path(__file__).with_name(file)) == expected, "Actor exam changed")
        for name, checksum in additional["checkpoints"].items():
            expected = (digest(v3 / "model.safetensors") if name == "v3"
                        else result["checkpoints"][name])
            check(checksum == expected, "Actor exam model changed")
            for group, summary in additional[name].items():
                items = recount(v3 / f"{name}-{group}.json", summary)
                check(prompts.setdefault(group, items) == items, "Actor exam question changed")
        audit = read(v3 / "audit.json")
        regression = read(v3 / "regression.json")
        check(regression["baseline_checks_passed"] and
              additional["checkpoints"]["v3"] == audit["checkpoint"] ==
              regression["weights_sha256"]["current"], "Inconsistent third checkpoint")
        for split in ("train", "valid", "binary", "test"):
            read_data(v3 / "data", split)
        for key in ("prior", "current"):
            for group, summary in audit[key].items():
                items = recount(v3 / f"{key}-{group}.json", summary)
                check(prompts[group] == items, "Third audit question changed")
        if (v3 / "swap.json").exists():
            swaps = read(v3 / "swap.json")
            check(swaps["checkpoint"] == audit["checkpoint"], "Diagnostic weights changed")
            check(swaps["code"] == digest(Path(__file__).with_name("swap01.py")),
                  "Diagnostic code changed")
            for variant in ("same", "action", "roles", "both"):
                recount(v3 / f"swap-{variant}.json", swaps[variant])
            print("Role and action substitutions verified")
        print("v3 results verified")
    print("Verified", {k: len(v) for k, v in prompts.items()})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
