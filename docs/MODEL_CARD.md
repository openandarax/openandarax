# Model Card - OpenAndarax 125M v0

## Overview

This document describes the first model released by the OpenAndarax project.

**Status:** Not yet trained. This card will be populated when the first model checkpoint is produced.

## Model Details

| Property | Value |
|----------|-------|
| Architecture | Transformer (decoder-only, GPT-2 style) |
| Parameters | ~125M |
| Context length | 1024 tokens |
| Vocabulary | 32,768 (byte-level BPE) |
| Training data | OpenAndarax data-v0 (Wikipedia + Gutenberg) |
| Training hardware | Single NVIDIA RTX 3060 6 GB |
| License | Apache 2.0 |

## Architecture Details

- Pre-norm with RMSNorm
- Rotary Positional Embeddings (RoPE)
- SwiGLU activation in feed-forward blocks
- Causal attention via PyTorch scaled_dot_product_attention

## Training

- Optimizer: AdamW
- Learning rate: 6e-4 with cosine decay
- Training tokens: ~2.5B
- Precision: bfloat16

Full training configuration: `configs/train/v0-1gpu.yaml`

## Evaluation

To be populated after first training run.

## Intended Use

This is a base language model released for research and educational purposes. It demonstrates the OpenAndarax reproducible training pipeline. It is not intended for production deployment or as a general-purpose assistant.

## Limitations

- Small model size limits capability on most benchmarks.
- English only.
- No instruction tuning or safety alignment.
- Base model may generate toxic, biased, or factually incorrect text.

## Reproducibility

To reproduce this model:

```
git clone https://github.com/openandarax/openandarax.git
cd openandarax
pip install -e ".[all]"
make all
```

Verify artifacts match the published checksums with `make verify`.
