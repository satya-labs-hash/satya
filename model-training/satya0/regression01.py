"""Replay the frozen Satya-0 exams before and after the 0.1 update."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

from probes import run as run_probes


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def binary_predictions(scores):
    # Match rights.assess: exact ties are unanswered and count as errors.
    return [None if a == b else int(b > a) for a, b in scores]


def check_counts(name, actual, saved):
    for field in ("correct", "both_correct", "ties", "pairs"):
        if actual[field] != saved[field]:
            raise ValueError(f"Archived {name} {field} differs: {actual[field]} vs {saved[field]}")


def changes(old, new):
    """Return a paired transition table with 1-based indices in archive order."""
    ids = {"retained": [], "improved": [], "regressed": [], "still_wrong": []}
    for i, (before, after) in enumerate(zip(old, new, strict=True), 1):
        if before:
            key = "retained" if after else "regressed"
        else:
            key = "improved" if after else "still_wrong"
        ids[key].append(i)
    return {"counts": {k: len(v) for k, v in ids.items()}, "indices": ids}


def compare(old, new):
    def both(outcomes):
        return [a and b for a, b in zip(outcomes[::2], outcomes[1::2], strict=True)]
    return {"questions": changes(old, new), "pairs": changes(both(old), both(new))}


def run(base, rights, current):
    import mlx.core as mx
    from tokenizers import Tokenizer
    from evaluate import completion_score, verify_corpus
    from model import load_model
    from rights import OPTIONS, assess, pack
    from train import log_json, measure, tokens

    roots = {"foundation": base, "prior": rights / "pretrained", "current": current}
    data = base / "data"
    config = read(base / "config.json")
    historical = read(base / "metrics.json")
    protocol = read(rights / "protocol.json")
    expected_tokenizer = config["training"]["tokenizer_sha256"]
    hashes = {}
    for name, folder in roots.items():
        if digest(folder / "data/tokenizer.json") != expected_tokenizer:
            raise ValueError(f"Tokenizer mismatch in {name}")
        if read(folder / "config.json")["model"] != config["model"]:
            raise ValueError(f"Architecture mismatch in {name}")
        hashes[name] = digest(folder / "model.safetensors")
    if hashes["foundation"] != historical["weights_sha256"] or hashes["foundation"] != protocol["parent_sha256"]:
        raise ValueError("Foundation checkpoint differs from the stored baseline")

    verify_corpus(data)
    stream = tokens(data, "test")
    heldout = read(data / "manifest.json")["splits"]["test"]
    if heldout["sections"] != 210 or len(stream) - 1 != historical["satya0"]["targets"]:
        raise ValueError("Unexpected statutory test split")
    tokenizer = Tokenizer.from_file(str(data / "tokenizer.json"))
    choices = [tokenizer.encode(t).ids for t in OPTIONS]
    if list(OPTIONS) != protocol["options"] or any(len(ids) != 1 for ids in choices):
        raise ValueError("Archived binary options changed")
    option_ids = mx.array([ids[0] for ids in choices])

    # Read transfer.py's saved pairs directly. Its runner writes to the old run.
    reversal = read(rights / "permission-reversal.json")
    role_sets = read(rights / "synthetic.json")
    archived = read(rights / "metrics.json")["pretrained"]
    mixed = read(base / "probes-satya0.json")
    prior = roots["prior"]
    benchmarks = {"permission_reversal": pack(reversal["pairs"], tokenizer)}
    references = {"permission_reversal": reversal["results"]["pretrained"]}
    for split in ("new_roles", "new_wording", "new_both"):
        benchmarks[split] = pack(role_sets[split], tokenizer)
        references[split] = {"scores": read(prior / f"{split}-scores.json"), "summary": archived[split]}

    report = {
        "weights_sha256": hashes,
        "tokenizer_sha256": expected_tokenizer,
        "models": {name: str(path) for name, path in roots.items()},
        "language": {"sections": heldout["sections"], "test_sha256": heldout["sha256"]},
        "tests": {name: {} for name in (*benchmarks, "mixed")},
        "indexing": "1-based in saved exam order, each pair contains two consecutive questions",
    }
    outcomes = {name: {} for name in report["tests"]}
    for name, folder in roots.items():
        print(f"Replaying archived exams on {name}", flush=True)
        net = load_model(folder)
        lm = measure(net, stream, config["training"]["batch"])
        report["language"][name] = lm
        if name == "foundation":
            for key in ("loss", "top1"):
                if not math.isclose(lm[key], historical["satya0"][key], abs_tol=1e-6):
                    raise ValueError(f"Statutory baseline {key} did not reproduce")

        for split, packed in benchmarks.items():
            metrics, scores = assess(net, packed, option_ids)
            predictions = binary_predictions(scores)
            labels = packed[2].tolist()
            correct = [a == b for a, b in zip(predictions, labels, strict=True)]
            outcomes[split][name] = correct
            report["tests"][split][name] = metrics
            if name == "prior":
                saved = references[split]
                check_counts(split, metrics, saved["summary"])
                if predictions != binary_predictions(saved["scores"]):
                    raise ValueError(f"Prior predictions differ on {split}")
            elif name == "foundation":
                saved = (reversal["results"]["foundation"]["summary"]
                         if split == "permission_reversal" else archived[f"initial_{split}"])
                check_counts(f"foundation/{split}", metrics, saved)

        result = run_probes(lambda prompt, completion: completion_score(net, tokenizer, prompt, completion))
        report["tests"]["mixed"][name] = {
            **result["summary"], "by_category": result["by_category"], "by_skill": result["by_skill"]
        }
        # Freeze question wording, candidate order and correct answer even if probes.py changes.
        correct = []
        for row, stored in zip(result["pairs"], mixed["pairs"], strict=True):
            for item, original in zip(row["questions"], stored["questions"], strict=True):
                if (item["prompt"], list(item["scores"]), item["answer"]) != (
                    original["prompt"], list(original["scores"]), original["answer"]
                ):
                    raise ValueError("Mixed exam changed")
                if name == "foundation" and item["prediction"] != original["prediction"]:
                    raise ValueError("Mixed exam did not reproduce on original weights")
                correct.append(item["correct"])
        outcomes["mixed"][name] = correct
        if name == "foundation":
            check_counts("mixed", result["summary"], historical["satya0"]["paired"])

    for split, rows in outcomes.items():
        test = report["tests"][split]
        for name in ("foundation", "prior"):
            test[f"{name}_to_current"] = compare(rows[name], rows["current"])
        print(split, test["prior_to_current"]["pairs"]["counts"], flush=True)
    language = report["language"]
    for name in ("foundation", "prior"):
        language[f"loss_delta_from_{name}"] = language["current"]["loss"] - language[name]["loss"]
    report["baseline_checks_passed"] = True
    log_json(current / "regression.json", report)
    print("Held-out language scores", json.dumps(language), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("rights", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    run(args.base, args.rights, args.current)
