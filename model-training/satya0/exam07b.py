"""Blind scoring for Satya 0.7b after lock. Verify leakage, grouping, full responses, and batch parity."""
from pathlib import Path
import sys, json, random
from collections import Counter
from lock07b import check_locked
from lock07 import digest, check, read
from audit07b import evaluate, record, export
from audit07 import history, parse, summary
from classify07b import Reader
from corpus05 import U

LOCK = "ce2219489ed7a61d21fe909bf3a419714443c5f81553e8e357ec640fcd30cb47"


def exams(root):
    check_locked(root)
    d = root / "satya07b"
    check(digest(d / "locked.json") == LOCK, "Wrong 0.7b lock")
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from satya0 import freshlaw07, freshfacts07, holdlaw07
    import holdfacts07
    bank = dict(law=list(freshlaw07.cases(root)), facts=list(freshfacts07.cases(root)))
    check(freshlaw07.fingerprint(bank["law"]) == read(d / "law-source/source.json")["cases_sha256"], "Law drift")
    past, origin = history(root)
    prior07_law = list(holdlaw07.cases(root))
    prior07_facts = list(holdfacts07.cases(root))
    seen = {(r["passage"], r["question"]) for r in past + parse(root / "satya04/regression.jsonl") + prior07_law + prior07_facts}
    sections = {k for r in origin + parse(root / "satya06/train.jsonl") + parse(root / "satya06/valid.jsonl") + prior07_law
                for k in r.get("sections", []) if k}
    train_text = {r["passage"] for r in parse(root / "satya06/train.jsonl") + parse(root / "satya06c/modifiers.jsonl")}
    for k, items in bank.items():
        group = Counter(r["id"] for r in items)
        check(len(group) == dict(law=18, facts=16)[k] and set(group.values()) == {dict(law=3, facts=4)[k]}, "Broken groups")
        for r in items:
            pair = r["passage"], r["question"]
            check(pair not in seen and not sections.intersection(r.get("sections", [])) and r["passage"] not in train_text, "Leakage")
            seen.add(pair)
            check((r["kind"] in ("direct", "equivalent")) == (r["label"] != U), "Inconsistent relation")
    return bank


def full(root, reader, bank, collect=False):
    d = root / "satya07b"
    allrows = []
    result = {}
    manifest = {}
    for k, items in bank.items():
        f = d / (k + "-raw.jsonl")
        if collect:
            from stable07 import extract
            raw = extract(reader.net, reader.tok, [dict(passage=t["passage"], question=t["question"]) for t in items])
            text = "".join(json.dumps(r) + "\n" for r in raw)
            if f.exists():
                check(f.read_text() == text, "GPU drift " + k)
            else:
                f.write_text(text)
        manifest[k] = digest(f)
        raw = parse(f)
        rows = evaluate(reader.config, raw, items)
        res = record(d, "blind-" + k, rows)
        # Also record 0.7 baseline summary on the exact same blind rows
        v7_rows = [dict(r, answer=r["v7"]) for r in rows]
        res["v7"] = summary(v7_rows)["answer"]
        res["lost_vs_07"] = sum(r["v7"] == r["label"] != r["answer"] for r in rows)
        res["recovered_vs_07"] = sum(r["answer"] == r["label"] != r["v7"] for r in rows)
        result[k] = res
        print(f"blind-{k} 0.6c={res['before']['correct']}/{res['n']} 0.7={res['v7']['correct']}/{res['n']} 0.7b={res['answer']['correct']}/{res['n']} "
              f"paired={res['before']['paired']}->{res['v7']['paired']}->{res['answer']['paired']}/{res['groups']} "
              f"unsup={res['before']['unsupported']}->{res['v7']['unsupported']}->{res['answer']['unsupported']} "
              f"lost_vs_06c={res['lost']} lost_vs_07={res['lost_vs_07']}", flush=True)
        allrows += rows
    if collect and not (d / "raw.json").exists():
        (d / "raw.json").write_text(json.dumps(manifest, indent=2))
    check(manifest == read(d / "raw.json"), "Input drift")
    export(d / "blind-errors.tsv", [r for r in allrows if r["answer"] != r["label"]])
    export(d / "blind-losses.tsv", [r for r in allrows if r["before"] == r["label"] != r["answer"]])
    (d / "blind.json").write_text(json.dumps(result, indent=2))
    return allrows


def live(root, reader, exam):
    d = root / "satya07b"
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from satya0 import holdlaw07
    import holdfacts07
    p07_law = evaluate(reader.config, parse(root / "satya07/law-raw.jsonl"), list(holdlaw07.cases(root)))
    p07_facts = evaluate(reader.config, parse(root / "satya07/facts-raw.jsonl"), list(holdfacts07.cases(root)))
    rows = exam + p07_law + p07_facts + evaluate(reader.config, *history(root))
    payload = [dict(passage=r["passage"], question=r["question"]) for r in rows]
    single = []
    for r in rows:
        out = reader.predict(r["passage"], r["question"])
        check(
            out["choice"] == r["answer"]
            and out["reason"] == r["why"]
            and out["candidate_subjects"] == r["spans"]
            and (out["assessment"] or {}) == r["assessment"]
            and out["citations"] == [dict(sentence=i, text=s) for i, s in zip(r["refs"], r["quotes"], strict=True)],
            "Single request mismatch " + r["id"],
        )
        single.append(out)
    ids = list(range(len(rows)))
    rng = random.Random(200742)
    tests = []
    for width, order in [(2, ids), (7, ids[::-1]), (32, rng.sample(ids, len(ids))),
                         (128, ids[1::2] + ids[::2]), (len(ids) + 12, ids + ids[:12])]:
        count = 0
        for j in range(0, len(order), width):
            indices = order[j:j + width]
            cases = [{**payload[i], "label": "unused", "id": "unused"} for i in indices]
            batch = reader.predict_many(cases)
            check(len(batch) == len(indices), "Input lost")
            for i, y in zip(indices, batch, strict=True):
                check(y == single[i], "Batch response drift " + rows[i]["id"])
                count += 1
        tests.append(dict(width=width, calls=count, mismatch=0))
        print("Verified", width, count, flush=True)
    check(reader.predict_many([]) == [], "Empty batch")
    mix = reader.predict_many([payload[0], dict(passage="", question="What?"), payload[0]])
    check(not mix[1]["model_called"] and mix[0] == mix[2] == single[0], "Empty input alignment")
    for p, q in [("Law.", " "), ("The secretary shall decide. " * 420, "What?")]:
        try:
            reader.predict(p, q)
        except ValueError:
            pass
        else:
            raise ValueError("Expected input rejection")
    path = d / "live.jsonl"
    path.write_text("".join(json.dumps(dict(id=r["id"], text=x, result=y)) + "\n"
                            for r, x, y in zip(rows, payload, single, strict=True)))
    info = dict(single=len(rows), exam=len(exam), mismatches=0, tests=tests,
                checks=sum(t["calls"] for t in tests), boundary=4, sha=digest(path))
    (d / "parity.json").write_text(json.dumps(info, indent=2))
    print(info)


def main(root):
    from reader07 import state
    from types import SimpleNamespace
    bank = exams(root)
    reader = Reader(root) if set(sys.argv) & {"--collect", "--live"} else SimpleNamespace(config=state(root))
    rows = full(root, reader, bank, "--collect" in sys.argv)
    if "--live" in sys.argv:
        live(root, reader, rows)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
