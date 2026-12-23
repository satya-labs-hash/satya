"""Satya-0: causal Transformer initialized entirely from a local random seed."""
from dataclasses import dataclass
from pathlib import Path
import json
import math

import mlx.core as mx
import mlx.nn as nn


@dataclass(frozen=True)
class Config:
    vocab: int
    width: int = 512
    heads: int = 8
    blocks: int = 9
    hidden: int = 1408
    context: int = 256


class Projection(nn.Module):
    def __init__(self, inputs, outputs, std=0.02):
        super().__init__()
        self.weight = mx.random.normal((outputs, inputs)) * std

    def __call__(self, x):
        return x @ self.weight.astype(x.dtype).T


class Block(nn.Module):
    def __init__(self, config):
        super().__init__()
        d = config.width
        self.heads = config.heads
        self.dim = d // self.heads
        if self.dim * self.heads != d or self.dim % 2:
            raise ValueError("Heads must evenly partition the width into even dimensions")
        residual_std = 0.02 / math.sqrt(2 * config.blocks)
        self.pre_attention = nn.RMSNorm(d)
        self.qkv = Projection(d, d * 3)
        self.out = Projection(d, d, residual_std)
        self.pre_feedforward = nn.RMSNorm(d)
        self.gate_up = Projection(d, 2 * config.hidden)
        self.down = Projection(config.hidden, d, residual_std)

    def __call__(self, x):
        batch, length, width = x.shape
        qkv = self.qkv(self.pre_attention(x).astype(mx.bfloat16))
        qkv = qkv.reshape(batch, length, 3, self.heads, self.dim)
        query, key, value = (qkv[:, :, i].transpose(0, 2, 1, 3) for i in range(3))
        def rotate(t):
            return mx.fast.rope(t, self.dim, traditional=False, base=10000, scale=1.0, offset=0)
        attended = mx.fast.scaled_dot_product_attention(
            rotate(query), rotate(key), value, scale=self.dim ** -0.5, mask="causal"
        )
        x = x + self.out(attended.transpose(0, 2, 1, 3).reshape(batch, length, width))
        gate, up = mx.split(self.gate_up(self.pre_feedforward(x).astype(mx.bfloat16)), 2, axis=-1)
        return x + self.down(nn.silu(gate) * up)


class Satya(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.context = config.context
        self.embedding = mx.random.normal((config.vocab, config.width)) * 0.02
        self.blocks = [Block(config) for _ in range(config.blocks)]
        self.norm = nn.RMSNorm(config.width)

    def representations(self, indices):
        if not 0 < indices.shape[1] <= self.context:
            raise ValueError("Sequence length outside model context")
        x = self.embedding[indices]
        for block in self.blocks:
            x = block(x)
        return self.norm(x)

    def __call__(self, indices):
        # Tied input/output weights. Parameters and residuals stay in float32.
        features = self.representations(indices).astype(mx.bfloat16)
        return (features @ self.embedding.astype(mx.bfloat16).T).astype(mx.float32)


def load_model(folder: Path):
    config = Config(**json.loads((folder / "config.json").read_text())["model"])
    model = Satya(config)
    model.load_weights(str(folder / "model.safetensors"), strict=True)
    model.eval()
    mx.eval(model.parameters())
    return model
