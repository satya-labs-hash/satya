"""Audit Satya 0.7b across all prior suites, 0.7 blind suites, and historical archive."""
from pathlib import Path
import sys, json, csv
from check01 import check
from train04 import parse
from verify03 import NAMES
from verify03b import safe
from reader07 import state, analyze_one, review as review07
from reader07b import review as review07b
from audit07 import tab, history, summary
from corpus05 import U


def evaluate(st, raw, gold):
    results = []
    for x, r in zip(raw, gold, strict=True):
        item = {k: x[k] for k in ("passage", "question", "raw", "route", "clauses")}
        if "passage" in r:
            check(all(item[k] == r[k] for k in ("passage", "question")), "Misaligned")
        c, b, old = analyze_one(item, st)
        if "before" in r:
            check(old["answer"] == r["before"], "Changed baseline " + str(r.get("id")))
        v7 = review07(c, b, old, st["model"])
        p = review07b(c, b, old, st["model"])
        src = p["sources"]
        check(not (p["answer"] == U and src), "Invalid reference")
        check(all(0 < i <= len(c["sentences"]) and c["sentences"][i - 1] in x["passage"] for i in src), "Missing source")
        for h in p["provisions"]:
            check(c["sentences"][h["sentence"] - 1][h["begin"]:h["end"]] == h["text"], "Mismatched span")
        rec = {k: r.get(k) for k in ("id", "category", "label", "kind", "sections", "holder", "sources", "historical")}
        results.append(dict(
            **rec,
            passage=x["passage"],
            question=x["question"],
            before=old["answer"],
            oldwhy=old["reason"],
            oldrefs=old["sources"],
            oldspans=old["provisions"],
            v7=v7["answer"],
            v7why=v7["reason"],
            answer=p["answer"],
            refs=src,
            spans=p["provisions"],
            assessment=p.get("assessment", {}),
            why=p["reason"],
            quotes=[c["sentences"][i - 1] for i in src],
        ))
    return results


def export(f, rows):
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow("题组 编号 原文 问题 标注 0.3c 0.6c 0.7 0.7b 上轮判断路径 本轮判断路径 原文主体 模型定位 问题主体 主体核对 资格条件 资格核对 应引 实引 原文引文 变动 节号 题型".split())
        for r in rows:
            z = r["assessment"]
            tr = {"same": "身份相符", "other": "不同身份", "unresolved": "未确定",
                  "supported": "满足", "missing": "未证实", "excluded": "不符合", "not_stated": "未单独识别限制"}
            old = NAMES[r["before"]]
            new = NAMES[r["answer"]]
            diff = "保持" if old == new else ("修正" if r["answer"] == r["label"] else "退步" if r["before"] == r["label"] else "仍错")
            w.writerow([safe(x) for x in [
                r["category"], r["id"], r["passage"], r["question"], NAMES[r["label"]],
                NAMES.get(r.get("v3"), ""), old, NAMES[r["v7"]], new,
                r["v7why"], r["why"], r["holder"] or "",
                " | ".join(t["text"] for t in r["spans"]), z.get("asked", ""),
                tr.get(z.get("identity"), ""), z.get("qualification", ""),
                tr.get(z.get("eligibility"), ""), str(r["sources"]), str(r["refs"]),
                " | ".join(r["quotes"]), diff, " | ".join(r["sections"] or []), r["kind"] or "",
            ]])


def record(d, name, rows):
    res = summary(rows)
    print(name, len(rows), res["before"]["correct"], res["answer"]["correct"],
          "lost/unsafe/citation_loss", res["lost"], res["unsafe"], res["source_loss"], flush=True)
    for r in rows:
        if r["answer"] != r["before"] and r["answer"] != r["label"]:
            print("check", r["id"], r["why"], r["passage"][:110], r["question"][:95], flush=True)
    export(d / (name + ".tsv"), rows)
    return res


def main(root, allsets):
    d = root / "satya07b"
    d.mkdir(parents=True, exist_ok=True)
    st = state(root)
    raw, items = history(root)
    hist = evaluate(st, raw, items)
    info = {}
    for k, rows in (("previous", hist), ("stress", hist[:42]), ("other", hist[42:])):
        info[k] = record(d, k, rows)
    targets = {(r["passage"], r["question"]) for r in parse(root / "satya07/baseline.jsonl") if r["category"] != "other"}
    tasks = [r for r in hist if (r["passage"], r["question"]) in targets]
    info["target"] = record(d, "12道复查", tasks)
    old11 = tab(root / "satya06c/11道逐题复查.tsv")
    items11 = {(r["原文"], r["问题"]) for r in old11}
    info["previous11"] = record(d, "上一阶段11道", [r for r in hist if (r["passage"], r["question"]) in items11])

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from satya0 import holdlaw07
    import holdfacts07
    for tag, mod, fname in (("prior07_law", holdlaw07, "law-raw.jsonl"),
                            ("prior07_facts", holdfacts07, "facts-raw.jsonl")):
        g = list(mod.cases(root))
        rw = parse(root / "satya07" / fname)
        info[tag] = record(d, tag, evaluate(st, rw, g))

    (d / "dev-results.json").write_text(json.dumps(info, indent=2))
    if allsets:
        from audit05 import inputs
        for k, rs in inputs(root):
            gold = tab(root / "satya06c" / ("old-" + k + ".tsv"))
            for r, g in zip(rs, gold, strict=True):
                check(r["id"] == g["编号"] and r["question"] == g["问题"] and r["passage"] == g["原文"], "Archive order changed")
                r["before"] = next(y for y in NAMES if NAMES[y] == g["0.6c"])
            result = evaluate(st, rs, rs)
            for r, s in zip(result, rs, strict=True):
                r["v3"] = s.get("previous")
            info[k] = record(d, "old-" + k, result)
        (d / "retention.json").write_text(json.dumps(info, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--all" in sys.argv)
