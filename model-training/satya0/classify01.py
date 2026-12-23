"""Local closed-choice inference for a short English rule and facts."""
import argparse
import json
from pathlib import Path

import mlx.core as mx
import numpy as np
from tokenizers import Tokenizer

from cases01 import LABELS, SUFFIX, digest
from model import load_model
from rights import logits_for
from stage01 import answer_ids


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("text", help="English rule, facts and the action being assessed")
    args = parser.parse_args()
    config = json.loads((args.run / "config.json").read_text())
    tokenizer_path = args.run / "data/tokenizer.json"
    if digest(tokenizer_path) != config["tokenizer_sha256"]:
        parser.error("Tokenizer does not match this training run")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    ids = tokenizer.encode(args.text.strip() + SUFFIX).ids
    if not args.text.strip() or len(ids) > config["model"]["context"]:
        parser.error("Supply a nonempty input that fits the model context including the suffix")
    model = load_model(args.run)
    logits = logits_for(model, mx.array([ids]), mx.array([len(ids)-1]), answer_ids(tokenizer))
    values = np.asarray(logits.astype(mx.float32).tolist()[0])
    if not np.isfinite(values).all():
        raise ValueError("Invalid model output")
    decision = LABELS[values.argmax()] if (values == values.max()).sum() == 1 else "tie"
    print(json.dumps({"experiment": "Satya-0.1", "choice": decision,
                      "raw_logits": dict(zip(LABELS, values.tolist()))}, indent=2))


if __name__ == "__main__":
    main()
