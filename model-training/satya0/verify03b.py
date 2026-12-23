"""CPU-only recount and export for Satya-0.3b. Reads saved logits, never runs a model."""
import csv
import math
from pathlib import Path
import sys

from cases01 import LABELS, digest, read_data
from check01 import check, read
from verify03 import NAMES, TESTS, decision


FINAL = {
    "final_law_actor": "最终法条题·换主体",
    "final_law_action": "最终法条题·换行为",
    "final_scope_absent": "最终模拟题·未列名",
    "final_scope_incidental": "最终模拟题·只被提及",
    "final_scope_action": "最终模拟题·换行为",
    "final_scope_control": "最终模拟题·两主体均有依据",
    "final_no_text": "最终法条题·去引文",
    "final_unrelated": "最终法条题·无关引文",
}
OLD = {
    "renamed": "更换名称", "original160": "更名前原题", "prior64": "双主体旧题",
    "unseen": "双主体独立题", "new_ordinary": "直接点名", "new_repeat": "重复名称",
    "new_absent": "未列明主体", "third": "第三人干扰", "same": "权限相同",
    "missing": "缺少主体", "repeated_names": "名字再次出现", "wording": "综合题一",
    "independent": "综合题二",
}
MODES = ("prior", "first", "second")


def decode(raw, threshold):
    check(len(raw) == 4 and all(map(math.isfinite, raw)), "Invalid candidate scores")
    return decision(raw, threshold)


def counts(labels, predictions):
    paired = list(zip(labels, predictions, strict=True))
    known = sum(y != "unknown" for y in labels)
    answered = set(LABELS[:3])
    return dict(
        total=len(labels), known=known, unknown=len(labels)-known,
        correct=sum(y == p for y, p in paired),
        correct_known=sum(y == p and y != "unknown" for y, p in paired),
        missed=sum(y != "unknown" and p not in answered for y, p in paired),
        wrong_known=sum(y != "unknown" and p in answered and y != p for y, p in paired),
        false_claim=sum(y == "unknown" and p in answered for y, p in paired),
    )


def verify_run(folder, parent, weights):
    cfg = read(folder/"config.json")
    state = read(folder/"progress.json")
    data = folder/"data"
    check(cfg["parent"] == parent and state["weights"] == weights, "Incorrect model lineage")
    check(cfg["dataset"] == digest(data/"manifest01.json"), "Changed dataset")
    check(cfg["encoder"] == digest(Path(__file__).with_name("scope03.py")), "Changed encoder")
    check(cfg["tokenizer"] == digest(data/"tokenizer.json"), "Changed tokenizer")
    check(tuple(cfg["labels"]) == tuple(LABELS[:3]), "Incorrect answer order")
    check(state["epoch"] == cfg["epochs"], "Incomplete training")
    rows = {s: read_data(data, s) for s in ("train", "valid", "binary")}
    texts = {s: [p for row in rows[s] for p in row["prompt"]] for s in ("train", "valid")}
    for s, questions in texts.items():
        check(len(set(questions)) == len(questions), "Duplicate in " + s)
    check(not set(texts["train"]).intersection(texts["valid"]), "Validation input overlap")
    sections = {s: {it["section"] for it in rows[s] if it.get("section")} for s in texts}
    check(not sections["train"].intersection(sections["valid"]), "Validation section overlap")
    updates = (len(texts["train"]) + len(rows["binary"])) // cfg["batch"]
    check(state["steps"] == (updates + updates//8)*cfg["epochs"], "Wrong training step count")
    answers = [v for r in rows["valid"] for v in r["label"]]
    candidates = []
    for epoch in range(1, cfg["epochs"]+1):
        validation = read(folder/f"validation-{epoch}.json")
        eligible = []
        for level in validation["grid"]:
            threshold = level["threshold"]
            predictions = [decode(v, threshold)[0] for v in validation["logits"]]
            stats = counts(answers, predictions)
            check(all(level[k] == v for k, v in stats.items()), "Grid decision counts differ")
            coverage = 1 - stats["missed"]/stats["known"]
            utility = stats["correct_known"] - 3*(stats["wrong_known"] + stats["false_claim"])
            check(math.isclose(coverage, level["coverage"], abs_tol=1e-9)
                  and utility == level["utility"], "Grid utility or coverage differs")
            if coverage >= .75:
                eligible.append((utility, -stats["false_claim"], stats["correct_known"], threshold))
        if eligible:
            selected = max(eligible)
            check(selected[-1] == validation["selected"]["threshold"], "Wrong epoch threshold")
            candidates.append((selected[0], -epoch, selected[-1]))
    check(candidates and max(candidates) == (state["best"], -state["best_epoch"], state["threshold"]),
          "Wrong chosen checkpoint or threshold")
    seen = set(texts["train"] + texts["valid"])
    seen.update(p for p, _ in rows["binary"])
    return state["threshold"], seen


def verify_items(rows, expected, threshold, context):
    size = expected["size"]
    check(rows and size > 0 and len(rows) % size == 0, "Invalid group length " + context)
    labels, predictions = [], []
    for item in rows:
        prediction, score = decode(item["raw"], threshold)
        check(item["label"] in LABELS and item["prediction"] == prediction, "Decode mismatch " + context)
        if score is not None:
            check(abs(item["score"] - score) < 1e-6, "Incorrect strength " + context)
        labels.append(item["label"])
        predictions.append(prediction)
    stats = counts(labels, predictions)
    good = [a == b for a, b in zip(labels, predictions, strict=True)]
    stats.update(tie=predictions.count("tie"), groups=len(rows)//size,
                 passed=sum(all(good[i:i+size]) for i in range(0, len(rows), size)))
    check(all(expected[k] == v for k, v in stats.items()), "Wrong group totals " + context)


def safe(value):
    text = str(value or "").replace("\n", " ").replace("\r", " ").replace("\t", " ")
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def verify(root, reviewed=False):
    folders = dict(zip(MODES, (root/"satya02-repeat", root/"satya03", root/("satya03c" if reviewed else "satya03b"))))
    current = folders["second"]
    variant = "复查版" if reviewed else "第二版"
    if reviewed:
        for split in ("train","valid"):
            for r in read_data(current/"data",split):
                if 'section' in r:
                    check(r["fact"] and all(r["fact"] in q for q in r["prompt"]), "Missing case facts")
    report = read(current/"evaluation.json")
    check(tuple(report["labels"]) == tuple(LABELS), "Unexpected evaluation label order")
    for name, expected in report["checksums"].items():
        check(digest(Path(__file__).with_name(name)) == expected, "Evaluation source changed " + name)
    groups = list(report["second"]["tests"])
    check(set(FINAL).issubset(groups), "Missing final tests")
    for mode, folder in folders.items():
        check(report[mode]["weights"] == digest(folder/"model.safetensors"), "Wrong weights " + mode)
        check(set(report[mode]["tests"]) == set(groups), "Different suites " + mode)
    thresholds = {"prior": None}
    seen = set()
    for mode, parent in (("first", "prior"), ("second", "first")):
        thresholds[mode], prompts = verify_run(folders[mode], report[parent]["weights"],
                                               report[mode]["weights"])
        seen.update(prompts)
    check(thresholds["second"] == report["threshold"], "Wrong final threshold")
    for mode, threshold in thresholds.items():
        check(report[mode].get("threshold", threshold) == threshold, "Threshold differs for " + mode)
    for branch in ("satya01-v1/data", "satya01-v2/data", "satya01-v3/data",
                   "satya02-data", "satya02-repeat/data"):
        for split in ("train", "valid"):
            seen.update(p for row in read_data(root/branch, split) for p in row["prompt"])
        seen.update(p for p, _ in read_data(root/branch, "binary"))

    exported = []
    for name in sorted(groups, key=lambda k: k not in FINAL):
        rows = [read(current/"eval"/mode/(name+".json")) for mode in MODES]
        target = report["second"]["tests"][name]
        for mode, items in zip(MODES, rows, strict=True):
            expected = report[mode]["tests"][name]
            check(expected["size"] == target["size"], "Inconsistent group sizes")
            verify_items(items, expected, thresholds[mode], mode+"/"+name)
        title = FINAL.get(name) or TESTS.get(name) or OLD.get(name.removeprefix("old_"), name)
        for index, (a, b, c) in enumerate(zip(*rows, strict=True)):
            check(all((r["id"], r["question"], r["label"]) ==
                      (c["id"], c["question"], c["label"]) for r in (a, b)), "Exam order mismatch")
            if name in FINAL:
                check(c["question"] not in seen, "Final question found in train or validation")
            y, p = c["label"], c["prediction"]
            outcome = ("正确" if y == p else "无依据仍下结论" if y == "unknown" else
                       "有依据但没回答" if p == "unknown" else "性质判断错")
            exported.append(["最终独立题" if name in FINAL else "回归题", title, safe(c["id"]),
                             1+index % target["size"], safe(c.get("section")), safe(c["question"]),
                             NAMES[y], *(NAMES[row["prediction"]] for row in (a, b, c)),
                             round(b["score"], 6), round(c["score"], 6), outcome])
    dest = current/"逐题对照.tsv"
    tmp = dest.with_suffix(".tsv.tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(["用途", "题组", "编号", "组内题号", "条文位置", "英文输入", "标准答案",
                         "0.2 最终", "0.3 第一版", "0.3 "+variant, "第一版判定分数（未校准）",
                         variant+"判定分数（未校准）", variant+"结果"])
        writer.writerows(exported)
    tmp.replace(dest)
    print("Checked and exported", len(exported), "questions", thresholds)


if __name__ == "__main__":
    verify(Path(sys.argv[1]), "--reviewed" in sys.argv[2:])
