"""Post-training diagnostic. Keep the claimant constant while reversing permission."""
import argparse
import json
from pathlib import Path

import mlx.core as mx
from tokenizers import Tokenizer

from model import load_model
from rights import NEW_ACTIONS, TEST_ROLES, OPTIONS, assess, pack
from train import log_json


def run(base, experiment):
    tokenizer = Tokenizer.from_file(str(base / "data/tokenizer.json"))
    choices = [tokenizer.encode(text).ids for text in OPTIONS]
    assert all(len(ids) == 1 for ids in choices)
    options = mx.array([ids[0] for ids in choices])
    pairs = []
    for role in TEST_ROLES:
        for action in NEW_ACTIONS:
            for clause in ("The {role} is {neg}allowed to {action}.",
                           "The {role} has {article} right to {action}."):
                pair = []
                for label in (0, 1):
                    rule = clause.format(role=role, action=action, neg="" if label else "not ",
                                         article="the" if label else "no")
                    pair.append((rule + f" The {role} asks to {action}. The request is", label))
                pairs.append(pair)
    packed = pack(pairs, tokenizer)
    results = {}
    for name, folder in [("foundation", base), ("pretrained", experiment / "pretrained"),
                         ("random", experiment / "random")]:
        net = load_model(folder)
        stats, scores = assess(net, packed, options)
        results[name] = {"summary": stats, "scores": scores}
        print(name, stats)
    log_json(experiment / "permission-reversal.json", {"pairs": pairs, "results": results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("experiment", type=Path)
    args = parser.parse_args()
    run(args.base, args.experiment)
