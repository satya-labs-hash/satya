"""Build a section-disjoint review dataset from the public Lexifina records."""

import argparse
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import random
import subprocess

import zstandard


REVISION = "07d1dc154aefdea4e156a0fdb794ed8ac71d43cc"
CORPORA = ("cfr", "usc", "stat", "pres", "scotus", "guid", "const")
SYSTEM = (
    "Classify a reported defect in a legal provision using the report and its excerpt. "
    "The excerpt may omit related law. Predict the outcome of a legal text re-review. "
    "Answer 1 for confirmed or 0 for rejected. Return one digit only."
)


def records(path):
    if path.suffix == ".zst":
        with zstandard.open(path, "rt", encoding="utf-8") as stream:
            yield from map(json.loads, stream)
    else:
        with path.open(encoding="utf-8") as stream:
            yield from map(json.loads, stream)


def split_for(section):
    bucket = int(sha256(section.encode()).hexdigest()[:8], 16) % 100
    return "test" if bucket < 15 else "valid" if bucket < 30 else "train"


def collect(root):
    reviews = root / "data" / "verify"
    revised = {
        row["id"]
        for file in ("round3.jsonl.zst", "review1209.jsonl")
        for row in records(reviews / file)
        if row.get("op") in {"withdraw", "kind"} and row.get("id")
    }
    seen = set()
    excluded = Counter()
    buckets = {}
    for corpus in CORPORA:
        path = reviews / f"verify_{corpus}.jsonl.zst"
        for row in records(path):
            upstream_id = sha1(row["fid"].encode()).hexdigest()[:12]
            if upstream_id in revised:
                excluded["later_review"] += 1
                continue
            fields = [row.get(key) for key in ("sid", "q", "why0", "type0")]
            label = {"confirmed": "1", "rejected": "0"}.get(row.get("v"))
            if not label or not all(isinstance(item, str) and item.strip() for item in fields):
                excluded["missing_fields"] += 1
                continue
            section, quote, claim, kind = map(str.strip, fields)
            if len(quote) > 950 or len(claim) > 450:
                excluded["long_input"] += 1
                continue
            fingerprint = (" ".join(quote.lower().split()), " ".join(claim.lower().split()))
            if fingerprint in seen:
                excluded["duplicate_quote_and_claim"] += 1
                continue
            seen.add(fingerprint)
            example = {
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": (
                        f"Provision excerpt: {quote}\n"
                        f"Reported issue ({kind}): {claim}"
                    )},
                    {"role": "assistant", "content": label},
                ],
            }
            provenance = {
                "id": upstream_id, "fid": row["fid"], "section": section, "corpus": corpus,
                "kind": kind, "label": label, "second_review_reason": row.get("why"),
                "source": f"data/verify/{path.name}",
            }
            buckets.setdefault((split_for(section), label), []).append((example, provenance))
    return buckets, excluded


def write_rows(path, rows):
    with path.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def file_hash(path):
    with path.open("rb") as stream:
        return sha256(stream.read()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("upstream", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--train", type=int, default=1536, help="Examples in a balanced training split")
    parser.add_argument("--valid", type=int, default=128)
    parser.add_argument("--test", type=int, default=200)
    args = parser.parse_args()
    revision = subprocess.check_output(
        ["git", "-C", str(args.upstream), "rev-parse", "HEAD"], text=True,
    ).strip()
    if revision != REVISION:
        parser.error(f"Expected reviewed upstream {REVISION}; found {revision}")
    args.output.mkdir(parents=True, exist_ok=True)
    buckets, excluded = collect(args.upstream)
    rng = random.Random(17)
    groups = {}
    verify = args.upstream / "data" / "verify"
    filenames = [
        *(f"verify_{name}.jsonl.zst" for name in CORPORA), "round3.jsonl.zst", "review1209.jsonl",
    ]
    manifest = {
        "revision": revision, "source_sha256": {name: file_hash(verify / name) for name in filenames},
        "exclusions": excluded, "splits": {},
    }
    for split in ("train", "valid", "test"):
        size = getattr(args, split)
        if size < 2 or size % 2:
            parser.error(f"{split} size must be positive and even")
        available = [buckets[(split, label)] for label in ("0", "1")]
        selected = []
        for examples in available:
            selected.extend(rng.sample(examples, min(size // 2, *(len(pool) for pool in available))))
        rng.shuffle(selected)
        output_file = args.output / f"{split}.jsonl"
        write_rows(output_file, (row for row, _ in selected))
        write_rows(args.output / f"{split}.sources.jsonl", (source for _, source in selected))
        groups[split] = {source["section"] for _, source in selected}
        manifest["splits"][split] = {
            "examples": len(selected), "sections": len(groups[split]),
            "data_sha256": file_hash(output_file),
            "by_label": dict(Counter(source["label"] for _, source in selected)),
            "by_corpus": dict(Counter(source["corpus"] for _, source in selected)),
        }
    assert not (groups["train"] & groups["valid"] or groups["train"] & groups["test"]
                or groups["valid"] & groups["test"]), "section leakage"
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2), flush=True)


if __name__ == "__main__":
    main()
