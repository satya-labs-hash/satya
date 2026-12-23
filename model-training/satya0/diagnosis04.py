"""Replay archived 0.2 / 0.3 decisions on CPU. No model or new test data is opened."""
from collections import Counter
import json
import math
from pathlib import Path

from cases01 import LABELS, digest
from check01 import check, read
from verify03 import TESTS, decision
from verify03b import FINAL, OLD, counts, decode


ROOT = Path(__file__).resolve().parents[1] / "runs"
SOURCE = ROOT / "satya03c"
ARCHIVE = ("prior", "first", "second", "readout")
FORCED = tuple(v + "_forced" for v in ARCHIVE)
MODES = ARCHIVE + ("first_at_second", "second_at_first",
                   "second_at_readout", "readout_at_second") + FORCED
LINKS = (
    ("prior", "first"), ("first", "second"), ("second", "readout"),
    ("prior", "second"), ("prior", "readout"), ("first", "readout"),
    # Two paths through each comparison. Effects depend on the operating point.
    ("first", "second_at_first"), ("second_at_first", "second"),
    ("first", "first_at_second"), ("first_at_second", "second"),
    ("second", "readout_at_second"), ("readout_at_second", "readout"),
    ("second", "second_at_readout"), ("second_at_readout", "readout"),
    ("prior_forced", "first_forced"), ("first_forced", "second_forced"),
    ("second_forced", "readout_forced"), ("prior_forced", "readout_forced"),
)
EXTRA_GROUPS = {
    "law_dev": ("law_actor", "law_action"),
    "law_final": ("final_law_actor", "final_law_action"),
    "scope_final": ("final_scope_absent", "final_scope_incidental", "final_scope_action"),
    "no_evidence_final": ("final_no_text", "final_unrelated"),
}


def outcome(y, p):
    if y == p:
        return "right"
    if p == "tie":
        return "tie"
    if y == "unknown":
        return "unsupported"
    return "refused" if p == "unknown" else "wrong_class"


def compare(rows, a, b):
    cells = Counter()
    paths = Counter()
    switched = 0
    for r in rows:
        x, z, y = r[a], r[b], r["label"]
        if x is None or z is None:
            continue  # Forced three-way predictions are undefined on unsupported questions.
        cells[outcome(y, x), outcome(y, z)] += 1
        if x != z:
            paths[f"{y}:{x}>{z}"] += 1
        switched += x != z and x in LABELS[:3] and z in LABELS[:3]
    return dict(changed=sum(paths.values()), switched_class=switched, changed_labels=paths,
                lost={k: n for (i, k), n in cells.items() if i == "right" and k != i},
                gained={k: n for (k, i), n in cells.items() if i == "right" and k != i},
                transitions={f"{i}>{k}": n for (i, k), n in sorted(cells.items())})


def metrics(rows, mode, size):
    subset = [r for r in rows if r[mode] is not None]
    result = counts([r["label"] for r in subset], [r[mode] for r in subset])
    if len(subset) == len(rows):
        check(len(rows) % size == 0, "Incomplete question group")
        result.update(groups=len(rows) // size, size=size, passed=sum(
            all(r[mode] == r["label"] for r in rows[i:i + size]) for i in range(0, len(rows), size)))
    if mode in ARCHIVE:
        result["refused_but_top_class_correct"] = sum(
            r[mode] == "unknown" and r[mode + "_forced"] == r["label"] for r in rows)
    return result


def summarize(rows, size):
    return dict(scores={v: metrics(rows, v, size) for v in MODES},
                changes={f"{a}>{b}": compare(rows, a, b) for a, b in LINKS})


def replay(key, saved):
    levels = {v: saved[v]["threshold"] for v in ARCHIVE[:3]}
    files = {v: SOURCE / "eval" / v / (key + ".json") for v in ARCHIVE}
    records = []
    for index, items in enumerate(zip(*(read(f) for f in files.values()), strict=True), 1):
        ref = items[0]
        row = {"id": ref["id"], "label": ref["label"], "level": items[3]["threshold"]}
        raw = {}
        for v, item in zip(ARCHIVE, items, strict=True):
            loc = f"{key}/{index}/{v}"
            check(all(item[k] == ref[k] for k in ("question", "id", "label")), loc)
            raw[v] = item["raw"]
            pred, score = decode(raw[v], levels.get(v, row["level"]))
            check(pred == item["prediction"] and (score == item["score"] or
                  math.isclose(score, item["score"], abs_tol=1e-7)), loc)
            row[v] = pred
            row[v + "_forced"] = decision(raw[v][:3])[0] if ref["label"] != "unknown" else None
        for v, other in (("first", "second"), ("second", "first"),
                         ("readout", "second"), ("second", "readout")):
            row[f"{v}_at_{other}"] = decision(raw[v], levels.get(other, row["level"]))[0]
        records.append(row)
    size = saved["second"]["tests"][key]["size"]
    summary = summarize(records, size)
    summary["title"] = FINAL.get(key) or TESTS.get(key) or OLD[key.removeprefix("old_")]
    summary["sha256"] = {v: digest(f) for v, f in files.items()}
    for v in ARCHIVE:
        old = saved[v]["tests"][key]
        for k, n in summary["scores"][v].items():
            if k != "refused_but_top_class_correct":
                check(n == old[k], f"Archived result mismatch {key}/{v}/{k}")
    return records, summary


def rename(data, original):
    pairs = list(zip(data["old_original160"], data["old_renamed"], strict=True))
    check(all((a["id"], a["label"]) == (b["id"], b["label"]) for a, b in pairs), "Rename mismatch")
    result = {}
    for v in MODES:
        both = [a[v] == b[v] == a["label"] for a, b in pairs]
        result[v] = dict(whole=sum(all(both[i:i + 4]) for i in range(0, len(both), 4)),
                         changed=sum(a[v] != b[v] for a, b in pairs))
    check(result["readout"] == original, "Rename results differ")
    return result


def training():
    result = {}
    for name in ("satya02-repeat", "satya03", "satya03c"):
        path = ROOT / name / "data"
        pairs = [json.loads(s) for s in (path / "train.jsonl").read_text().splitlines()]
        binary = [json.loads(s) for s in (path / "binary.jsonl").read_text().splitlines()]
        result[name] = dict(pairs=len(pairs), category=Counter(r["category"] for r in pairs),
                            labels=Counter(y for r in pairs for y in r["label"]),
                            auxiliary_binary=Counter(r[1] for r in binary),
                            files={f: digest(path / f) for f in ("train.jsonl", "binary.jsonl")})
    result["readout_extra"] = Counter(r["label"] for r in read(SOURCE / "near.json")["examples"])
    return result


def main():
    saved = read(SOURCE / "evaluation.json")
    saved["readout"] = read(SOURCE / "final.json")
    check(tuple(saved["labels"]) == LABELS, "Label order mismatch")
    data, groups = {}, {}
    for key in saved["second"]["tests"]:
        data[key], groups[key] = replay(key, saved)
    extra = {}
    for key, parts in EXTRA_GROUPS.items():
        sizes = {groups[k]["scores"]["second"]["size"] for k in parts}
        check(len(sizes) == 1, "Mixed group sizes")
        extra[key] = summarize([r for k in parts for r in data[k]], sizes.pop())
        extra[key]["parts"] = parts
    families = {}
    for row in data["old_independent"]:
        families.setdefault(row["id"].split("-")[0], []).append(row)
    columns = ("id", "label", "level") + MODES
    result = {
        "guide": [
            "prior 为 0.2 四选一，first 为 0.3a，second 为 0.3c 网络，readout 为 0.3c 含校准层。",
            "rows 按 row_columns 保存。题组名和组内行序同 runs/satya03c/eval/{版本}/{题组}.json，id 可重复。",
            "X_at_Y 用 X 的原始分套用 Y 的门槛。level 为该题校准后采用的门槛。分数没有跨版本概率含义。",
            "forced 只算有依据的题，按允许、禁止、必须三类最高分作答。真实运行时未知材料是否充分。",
            "lost 为原对现错，gained 为原错现对。refused 有据拒答，wrong_class 有据错判，unsupported 无据仍下判断。",
            "changed 含拒答变化，switched_class 只计两次都作答但改类别。passed 为整组全对，rename.whole 要求原题与更名八问全对。",
            "changed_labels 按 标注:旧答案>新答案 计数。independent_families 按综合题二的题号前缀拆分，前缀不代表标注。",
            "aggregate 是已有分组的合并视图。重名、改写、删引文等会复用底题，不可相加当独立样本。",
            "training 仅统计存档题目。模型和训练数据同时变化，不能由此认定某类题量导致了退步。",
        ],
        "thresholds": {v: saved[v]["threshold"] for v in ARCHIVE[:3]},
        "weights": {v: saved[v]["weights"] for v in ARCHIVE[:3]},
        "calibration_sha256": digest(SOURCE / "calibration.json"),
        "training": training(), "rename": rename(data, saved["readout"]["rename"]),
        "independent_families": {k: summarize(rows, 2) for k, rows in families.items()},
        "aggregate": extra, "groups": groups, "row_columns": columns,
        "rows": {k: [[r[c] for c in columns] for r in rows] for k, rows in data.items()},
    }
    out = ROOT / "satya04-diagnosis" / "changes.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n")
    print(f"Replayed {len(groups)} sets, {sum(map(len,data.values()))} rows per version. {out}")


if __name__ == "__main__":
    main()
