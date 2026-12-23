"""Post-training diagnostic. Change only the nouns or activity in identical training groups."""
from collections import Counter
import json
from pathlib import Path
import random
import re
import sys

from tokenizers import Tokenizer

from actor_eval01 import evaluate_groups
from audit01 import evaluate
from cases01 import ACTIONS, ROLES, digest, read_data
from check01 import read, recount, check
from model import load_model
from train import log_json


def construct(run):
    sample = read(run / "v3-actors_train.json")
    role_pattern = re.compile(r"\b(?:" + "|".join(ROLES["train"]) + r")\b")
    rng = random.Random(730)
    sets = {"same": [], "roles": [], "action": [], "both": []}
    for i in range(0, len(sample), 4):
        text = sample[i]["question"]
        roles = sorted(set(role_pattern.findall(text)))
        acts = [act for act in ACTIONS["train"] if act in text]
        check(len(roles) == 2 and len(acts) == 1, "Ambiguous transformation")
        new_roles = dict(zip(roles, rng.sample(ROLES["valid"], 2), strict=True))
        activity = rng.choice(ACTIONS["valid"])
        for variant, rows in sets.items():
            for pos in (i, i+2):
                prompts = []
                for item in sample[pos:pos+2]:
                    p = item["question"]
                    check(set(role_pattern.findall(p)) == set(roles) and acts[0] in p, "Inconsistent group")
                    if variant in ("roles", "both"):
                        p = role_pattern.sub(lambda m: new_roles[m.group()], p)
                    if variant in ("action", "both"):
                        p = p.replace(acts[0], activity)
                    prompts.append(p)
                rows.append({"id":sample[pos]["id"], "prompt":prompts, "category":variant,
                             "label":[x["label"] for x in sample[pos:pos+2]]})
    return sets


def run_analysis(run):
    checkpoint = digest(run / "model.safetensors")
    check(checkpoint == read(run / "actors-final.json")["checkpoints"]["v3"], "Model changed")
    model = load_model(run)
    tokenizer = Tokenizer.from_file(str(run / "data/tokenizer.json"))
    seen = {p for r in read_data(run / "data", "train") for p in r["prompt"]}
    results = {"checkpoint":checkpoint, "code":digest(Path(__file__))}
    for name, rows in construct(run).items():
        prompts = [p for r in rows for p in r["prompt"]]
        check(all((p in seen) == (name == "same") for p in prompts), "Unexpected training overlap")
        summary, details = evaluate(model, rows, tokenizer)
        summary.update(evaluate_groups(details))
        summary["distinct_inputs"] = len(set(prompts))
        path = run / f"swap-{name}.json"
        log_json(path, details)
        recount(path, summary)
        if name == "same":
            check([d["prediction"] for d in details] ==
                  [d["prediction"] for d in read(run / "v3-actors_train.json")], "Baseline changed")
        results[name] = summary
        print(name, {k:summary[k] for k in ("all_4_correct","groups_4","correct","n","distinct_inputs")})
    log_json(run / "swap.json", results)


if __name__ == "__main__":
    run_analysis(Path(sys.argv[1]))
