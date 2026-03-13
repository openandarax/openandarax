# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Transformer language model — pure PyTorch implementation."""

from dataclasses import dataclass


@dataclass
class ModelConfig:
    vocab_size: int = 32768
    n_layers: int = 12
    n_heads: int = 12
    d_model: int = 768
    d_ff: int = 3072  # 4 * d_model
    max_seq_len: int = 1024
    dropout: float = 0.0
    rope_theta: float = 10000.0


# TODO: Implement in Step 5
# Components to build:
# - RMSNorm
# - Rotary positional embeddings (RoPE)
# - Multi-head self-attention with causal mask (using F.scaled_dot_product_attention)
# - SwiGLU feed-forward block
# - Transformer block (attention + FFN + residual + norm)
# - Full model: embedding + N blocks + final norm + LM head
# ---------------------------------------------------------------------------
# End of transformer.py
# ---------------------------------------------------------------------------
