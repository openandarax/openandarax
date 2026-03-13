# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Text cleaning: unicode normalization, whitespace, HTML entities.

This module processes extracted JSONL shards. It reads documents,
cleans their text, and writes cleaned documents to new shards.

Cleaning rules:
    1. Unicode NFC normalization
    2. HTML entity decoding (&amp; -> &, etc.)
    3. Control character removal (except newlines and tabs)
    4. Whitespace normalization (collapse runs of spaces, strip trailing)
    5. Blank line collapsing (max 2 consecutive newlines)
"""

import html
import json
import logging
import re
import unicodedata
from pathlib import Path

import zstandard as zstd

log = logging.getLogger("openandarax.data.clean")

# Regex: control characters except \n and \t
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")

# Regex: runs of spaces (not newlines)
_MULTI_SPACES = re.compile(r"[^\S\n]+")

# Regex: 3+ newlines -> 2 newlines
_MULTI_NEWLINES = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    """Apply all cleaning rules to a text string."""
    # 1. Unicode NFC normalization
    text = unicodedata.normalize("NFC", text)

    # 2. Decode HTML entities
    text = html.unescape(text)

    # 3. Remove control characters
    text = _CONTROL_CHARS.sub("", text)

    # 4. Collapse runs of spaces (preserve newlines)
    text = _MULTI_SPACES.sub(" ", text)

    # 5. Collapse excessive blank lines
    text = _MULTI_NEWLINES.sub("\n\n", text)

    # 6. Strip leading/trailing whitespace
    text = text.strip()

    return text


def run(input_dir: Path, output_dir: Path) -> list[Path]:
    """Clean all JSONL shards in input_dir, write results to output_dir.

    Args:
        input_dir: Directory containing .jsonl.zst shard files.
        output_dir: Directory to write cleaned .jsonl.zst shard files.

    Returns:
        List of paths to cleaned shard files.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    shard_files = sorted(input_dir.glob("*.jsonl.zst"))

    if not shard_files:
        log.warning("No shards found in %s", input_dir)
        return []

    output_paths = []
    total_docs = 0
    dctx = zstd.ZstdDecompressor()
    cctx = zstd.ZstdCompressor(level=3)

    for shard_path in shard_files:
        out_path = output_dir / shard_path.name
        output_paths.append(out_path)
        docs_in_shard = 0

        with (
            open(shard_path, "rb") as fin,
            open(out_path, "wb") as fout,
        ):
            reader = dctx.stream_reader(fin)
            writer = cctx.stream_writer(fout)
            raw = reader.read().decode("utf-8")

            for line in raw.strip().split("\n"):
                if not line:
                    continue
                doc = json.loads(line)
                doc["text"] = clean_text(doc["text"])

                # Drop documents that become empty after cleaning
                if not doc["text"]:
                    continue

                out_line = json.dumps(doc, ensure_ascii=False) + "\n"
                writer.write(out_line.encode("utf-8"))
                docs_in_shard += 1

            writer.close()

        total_docs += docs_in_shard

    log.info("Cleaned %d documents across %d shards", total_docs, len(output_paths))
    return output_paths


# ---------------------------------------------------------------------------
# End of clean.py
# ---------------------------------------------------------------------------
