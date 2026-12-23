"""One English rule followed by the question. No actor labels or gold answers are supplied."""
import argparse
from pathlib import Path
import json

from tokenizers import Tokenizer

from cases01 import LABELS, digest
from match02 import load_marked, vectors
from stage01 import answer_ids, scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("text",help="English rule and question, with question in the final sentence")
    parser.add_argument("--off", action="store_true", help="Diagnostic only, withhold the overlap signal")
    parser.add_argument("--last-only",action="store_true",help="Disable short follow-up context repair")
    args = parser.parse_args()
    config = json.loads((args.run/"config.json").read_text())
    tok = args.run/"data/tokenizer.json"
    if digest(tok) != config["tokenizer_sha256"]:
        parser.error("Unexpected tokenizer")
    tokenizer = Tokenizer.from_file(str(tok))
    prompt = args.text.strip()
    repeat = "repeat_init" in config
    if repeat:
        from repeat02 import load_repeat, vectors as repeated_vectors
        from context02 import context_vectors, window
        if not args.last_only:
            repeated_vectors = context_vectors
    try:
        x,pos = (repeated_vectors([prompt],tokenizer) if repeat and not args.off
                 else vectors([prompt], tokenizer, not args.off))
    except ValueError as exc:
        parser.error(str(exc))
    net = load_repeat(args.run) if repeat else load_marked(args.run)
    raw = scores(net,(x,pos,None),answer_ids(tokenizer))[0]
    selected = LABELS[raw.argmax()] if (raw==raw.max()).sum()==1 else "tie"
    result = {"experiment":"Satya-0.2", "input_flag":not args.off,
              "expanded":bool(repeat and not (args.off or args.last_only) and window(prompt)!=prompt),
              "flagged_token_count":int((x>=tokenizer.get_vocab_size()).sum()),
              "flagged_more_than_once":int((x>=2*tokenizer.get_vocab_size()).sum()),
              "choice":selected,"raw_logits":dict(zip(LABELS,raw.tolist())),
              "checkpoint":digest(args.run/"model.safetensors")}
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
