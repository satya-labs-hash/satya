"""Seal Satya 0.7b code, prior retention checks, and untouched 0.7b blind test files before scoring."""
from pathlib import Path
import json, sys
from cases01 import digest
from check01 import check, read
from lock07 import check_locked as older
from audit07b import state, evaluate, record, parse
from retention04 import compare
from checks07 import cases

HOLD = {
    "freshlaw07.py": "ab62e12b1a85099a65bd1a15fd13b4b804513c6e933dff5cefba5c08e19be642",
    "freshfacts07.py": "731990474701f13de7789ca8d27fee8176a8063731e8756770062340eba9a6d0",
}
CODE = "reader07b classify07b audit07b lock07b".split()


def identity(root):
    older(root)
    for f, h in HOLD.items():
        check(digest(Path(__file__).with_name(f)) == h, "Held-out 0.7b set changed: " + f)
    return dict(
        previous=digest(root / "satya07/locked.json"),
        tests=HOLD,
        code={n: digest(Path(__file__).with_name(n + ".py")) for n in CODE},
    )


def check_locked(root):
    check(identity(root) == read(root / "satya07b/locked.json"), "Frozen 0.7b inputs changed")


def seal(root):
    d = root / "satya07b"
    prior = read(d / "retention.json")
    for name, item in prior.items():
        check(not any(item[k] for k in ("lost", "unsafe", "source_loss")), "Regression in " + name)
    check(prior["target"]["answer"]["correct"] == 12 and prior["stress"]["answer"]["joint"] == 21, "Unresolved cases")
    check(prior["previous11"]["answer"]["correct"] == 11, "Old regressions")
    check(compare(root / "satya04/regression.jsonl", d / "old-archive.tsv", "0.7b")["passes_strict_retention"], "Archive")
    control = evaluate(state(root), parse(root / "satya07/control-raw.jsonl"), list(cases()))
    record(d, "checks", control)
    check(all(t["label"] == t["answer"] and t["sources"] == t["refs"] for t in control), "Control failure")
    info = identity(root)
    p = d / "locked.json"
    if not p.exists():
        with p.open("x") as f:
            json.dump(info, f, indent=2)
    check_locked(root)
    print(digest(p))


if __name__ == "__main__":
    seal(Path(sys.argv[1]))
