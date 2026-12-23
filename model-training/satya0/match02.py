"""One optional, learned query-overlap embedding for Satya. Never reads a label at inference."""
from collections import Counter
import json
from pathlib import Path
import re

import mlx.core as mx
import numpy as np

from cases01 import SUFFIX, LABELS, digest
from model import Satya, Config

WORD = re.compile(r"[^\W_]+", re.UNICODE)
BOUNDARY = re.compile(r"""[.?!]["'”’)]*\s+""")


def overlap(prompt):
    """Find all words mentioned once in the preceding text and repeated in the last sentence."""
    ends = [b.end() for b in BOUNDARY.finditer(prompt)]
    if not ends:
        return []
    cut = ends[-1]
    terms = list(WORD.finditer(prompt[:cut]))
    counts = Counter(m[0].casefold() for m in terms)
    question = {m[0].casefold() for m in WORD.finditer(prompt[cut:])}
    return [(m.start(),m.end()) for m in terms
            if counts[m[0].casefold()]==1 and m[0].casefold() in question]


def add_flag(ids, offsets, spans, vocab):
    marked = []
    for token,(start,end) in zip(ids, offsets, strict=True):
        hit = any(start < right and left < end for left,right in spans)
        marked.append(token + (vocab if hit else 0))
    return marked


def vectors(prompts, tokenizer, active=True):
    texts = [p.strip() for p in prompts]
    if any(not p for p in texts):
        raise ValueError("Empty question")
    enc = tokenizer.encode_batch([p+SUFFIX for p in texts])
    vocab = tokenizer.get_vocab_size()
    inputs = [add_flag(e.ids, e.offsets, overlap(p), vocab) if active else e.ids
              for p,e in zip(texts,enc,strict=True)]
    return pad(inputs)


def pad(inputs):
    maximum = max(map(len,inputs))
    if maximum > 256:
        raise ValueError("No truncation allowed")
    x = np.zeros((len(inputs),maximum),dtype=np.int32)
    pos = np.array([len(v)-1 for v in inputs], dtype=np.int32)
    for i,seq in enumerate(inputs):
        x[i,:len(seq)] = seq
    return x,pos


def encode_marked(rows, tokenizer):
    texts = [p for row in rows for p in row["prompt"]]
    labels = [LABELS.index(a) for row in rows for a in row["label"]]
    if len(texts) != len(labels):
        raise ValueError("Wrong answer count")
    return *vectors(texts,tokenizer), np.array(labels,dtype=np.int32)


class MatchSatya(Satya):
    """The offset in an input ID represents a flag only. It never indexes a new word."""
    def __init__(self, config):
        super().__init__(config)
        self.vocab = config.vocab
        self.marker = mx.random.normal((config.width,)) * .055

    def representations(self, indices):
        if not 0 < indices.shape[1] <= self.context:
            raise ValueError("Sequence length outside model context")
        hit = (indices >= self.vocab)
        true_ids = mx.where(hit, indices-self.vocab, indices)
        x = self.embedding[true_ids] + hit[...,None].astype(mx.float32)*self.marker
        for block in self.blocks:
            x = block(x)
        return self.norm(x)


def initialize(prior):
    from model import load_model
    original = load_model(prior)
    cfg = Config(**json.loads((prior/"config.json").read_text())["model"])
    mx.random.seed(502)
    model = MatchSatya(cfg)
    model.update(original.parameters(), strict=True)
    mx.eval(model.parameters())
    return model


def load_marked(run):
    settings = json.loads((run/"config.json").read_text())
    if settings.get("overlap_sha256") != digest(Path(__file__)):
        raise ValueError("Unexpected feature encoder")
    net = MatchSatya(Config(**settings["model"]))
    net.load_weights(str(run/"model.safetensors"),strict=True)
    net.eval()
    mx.eval(net.parameters())
    return net
