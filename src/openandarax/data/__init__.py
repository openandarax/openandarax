# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""
Data pipeline: download, clean, filter, and deduplicate training text.

INPUT:  Remote data sources (Wikipedia dumps, Gutenberg mirrors, etc.)
OUTPUT: data/processed/{source}/*.jsonl.zst  — one JSON object per line:
        {"text": "...", "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "..."}

        data/processed/manifest.json — shard list with sizes and sha256 checksums

A data contributor adds a new source module in sources/ that implements:
    download(config, output_dir) -> list of raw files
    extract(raw_files, output_dir) -> list of JSONL shard paths
"""
# ---------------------------------------------------------------------------
# End of __init__.py
# ---------------------------------------------------------------------------
