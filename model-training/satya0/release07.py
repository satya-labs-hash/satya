"""Verify Satya 0.7b ledger, strict retention, live parity, and release gate."""
import json, sys
from pathlib import Path
from lock07b import check_locked
from lock07 import digest, check, read
from retention04 import compare


def main(root):
    check_locked(root)
    d = root / "satya07b"
    old = compare(root / "satya04/regression.jsonl", d / "old-archive.tsv", "0.7b")
    check(old["passes_strict_retention"], "Archive drift")
    parity = read(d / "parity.json")
    check(parity["sha"] == digest(d / "live.jsonl"), "Live log drift")
    check(parity["mismatches"] == 0, "Batch mismatch")
    ret = read(d / "retention.json")
    blind = read(d / "blind.json")

    ret_losses = {k: v["lost"] for k, v in ret.items() if v["lost"]}
    ret_unsafe = {k: v["unsafe"] for k, v in ret.items() if v["unsafe"]}
    ret_src = {k: v["source_loss"] for k, v in ret.items() if v["source_loss"]}
    blind_losses = {k: v["lost"] for k, v in blind.items() if v["lost"]}
    blind_unsafe = {k: v["unsafe"] for k, v in blind.items() if v["unsafe"]}
    blind_src = {k: v["source_loss"] for k, v in blind.items() if v["source_loss"]}

    gate = dict(
        version="0.7b",
        lock_sha=digest(d / "locked.json"),
        archive_correct=ret["archive"]["answer"]["correct"],
        archive_total=old["rows"],
        archive_recovered_vs_03c=old["recovered"],
        archive_strict_retention=old["passes_strict_retention"],
        previous_627=dict(before=ret["previous"]["before"]["correct"], answer=ret["previous"]["answer"]["correct"]),
        stress_42=dict(before=ret["stress"]["before"]["correct"], answer=ret["stress"]["answer"]["correct"],
                       paired=ret["stress"]["answer"]["paired"], joint=ret["stress"]["answer"]["joint"]),
        target_12=ret["target"]["answer"]["correct"],
        previous_11=ret["previous11"]["answer"]["correct"],
        prior07_law=dict(n=ret["prior07_law"]["n"], before=ret["prior07_law"]["before"]["correct"],
                         answer=ret["prior07_law"]["answer"]["correct"], paired=ret["prior07_law"]["answer"]["paired"],
                         unsupported=ret["prior07_law"]["answer"]["unsupported"]),
        prior07_facts=dict(n=ret["prior07_facts"]["n"], before=ret["prior07_facts"]["before"]["correct"],
                           answer=ret["prior07_facts"]["answer"]["correct"], paired=ret["prior07_facts"]["answer"]["paired"],
                           unsupported=ret["prior07_facts"]["answer"]["unsupported"]),
        blind_law=dict(n=blind["law"]["n"], before=blind["law"]["before"]["correct"], v7=blind["law"]["v7"]["correct"],
                       answer=blind["law"]["answer"]["correct"], paired=blind["law"]["answer"]["paired"],
                       groups=blind["law"]["groups"], unsupported=blind["law"]["answer"]["unsupported"],
                       lost=blind["law"]["lost"], unsafe=blind["law"]["unsafe"], source_loss=blind["law"]["source_loss"]),
        blind_facts=dict(n=blind["facts"]["n"], before=blind["facts"]["before"]["correct"], v7=blind["facts"]["v7"]["correct"],
                         answer=blind["facts"]["answer"]["correct"], paired=blind["facts"]["answer"]["paired"],
                         groups=blind["facts"]["groups"], unsupported=blind["facts"]["answer"]["unsupported"],
                         lost=blind["facts"]["lost"], unsafe=blind["facts"]["unsafe"], source_loss=blind["facts"]["source_loss"]),
        live_single=parity["single"],
        batch_checks=parity["checks"],
        batch_mismatches=parity["mismatches"],
        retention_losses=ret_losses,
        retention_unsafe=ret_unsafe,
        retention_source_loss=ret_src,
        blind_losses=blind_losses,
        blind_unsafe=blind_unsafe,
        blind_source_loss=blind_src,
        passes_retention=not (ret_losses or ret_unsafe or ret_src or blind_losses or blind_unsafe or blind_src or parity["mismatches"]),
    )
    (d / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    print(json.dumps(gate, indent=2, ensure_ascii=False))
    if "--require-no-loss" in sys.argv and not gate["passes_retention"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
