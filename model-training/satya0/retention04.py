"""Fail an attempted replacement on any newly lost answer in the locked archive."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from verify03 import NAMES
from verify03b import safe

ARCHIVE = "058dd4ad3fc356713ddc48bef5fdd3ca3df16cec234882e0bd5cc55b5cdfdc52"


def compare(path, candidate, column):
    reference = path.read_bytes()
    if hashlib.sha256(reference).hexdigest() != ARCHIVE:
        raise ValueError("Expected the original 0.3c comparison bank")
    bank = map(json.loads, reference.splitlines())
    lost, recovered, new_wrong = [], 0, []
    total = 0
    with candidate.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        for i, (a, b) in enumerate(zip(bank, rows, strict=True), 1):
            gold, previous = NAMES[a["label"]], NAMES[a["previous"]]
            key = [safe(a[k]) for k in ("category", "id", "passage", "question")]
            if [b[k] for k in ("题组", "编号", "原文", "问题", "标注", "0.3c")] != key + [gold, previous]:
                raise ValueError(f"Unmatched example at data row {i}")
            predicted = b[column]
            unknown = NAMES["unknown"]
            if predicted not in {NAMES[k] for k in ("permitted","prohibited","required","unknown")}:
                raise ValueError(f"Invalid answer at data row {i}")
            total += 1
            item = dict(row=i, category=a["category"], id=a["id"], gold=gold, before=previous, now=predicted)
            if gold == previous and predicted != gold:
                lost.append(item)
            if previous != gold and predicted == gold:
                recovered += 1
            if previous == unknown and predicted not in (gold, unknown):
                new_wrong.append(item)
    return dict(rows=total, recovered=recovered, lost=lost, abstained_to_wrong=new_wrong,
                passes_strict_retention=not (lost or new_wrong))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--candidate", type=Path)
    p.add_argument("--column", default="0.4")
    p.add_argument("--require-no-loss", action="store_true")
    args = p.parse_args()
    d = args.root / "satya04"
    result = compare(d/"regression.jsonl", args.candidate or d/"旧能力复查.tsv", args.column)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if not args.candidate and args.column == "0.4":
        (d/"retention.json").write_text(text+"\n")
    print(text)
    if args.require_no_loss and not result["passes_strict_retention"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
