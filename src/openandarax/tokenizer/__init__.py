# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""
Tokenizer: train a BPE tokenizer and encode the corpus to token shards.

INPUT:  data/processed/{source}/*.jsonl.zst (JSONL text)
OUTPUT: tokenizer/openandarax-v0/tokenizer.json  — trained tokenizer
        data/tokenized/shard-{NNN}.bin            — flat uint16 token arrays
        data/tokenized/manifest.json              — shard metadata + checksums
"""
# ---------------------------------------------------------------------------
# End of __init__.py
# ---------------------------------------------------------------------------
