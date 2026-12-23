"""Score possible English continuations, or preview greedy text completion locally."""
import argparse
from pathlib import Path

import mlx.core as mx
from tokenizers import Tokenizer

from model import load_model
from evaluate import completion_score


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("prompt", help="English prefix without trailing whitespace")
    parser.add_argument("--choices", nargs="+", help="Compare candidate continuations")
    parser.add_argument("--tokens", type=int, default=40)
    args = parser.parse_args()
    net = load_model(args.folder)
    tokenizer = Tokenizer.from_file(str(args.folder / "data" / "tokenizer.json"))
    prompt = args.prompt.strip()
    ids = tokenizer.encode(prompt).ids
    if not 0 < len(ids) <= net.context or args.tokens < 1:
        parser.error(f"Use a prompt of 1 to {net.context} tokens and a positive continuation length")
    print("Satya-0 experimental text completion")
    if args.choices:
        for choice in args.choices:
            completion = " " + choice.strip()
            score = completion_score(net, tokenizer, prompt, completion)
            print(f"{choice}\tlog probability {score:.4f}")
        return
    for _ in range(args.tokens):
        logits = net(mx.array([ids[-net.context:]]))[0, -1]
        new_id = int(mx.argmax(logits).item())
        if new_id == tokenizer.token_to_id("<|section|>"):
            break
        ids.append(new_id)
    print(tokenizer.decode(ids))


if __name__ == "__main__":
    main()
