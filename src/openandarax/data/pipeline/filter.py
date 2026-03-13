# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Quality filtering for extracted and cleaned text.

Filters applied (in order):
    1. Minimum document length (in characters)
    2. Alphabetic character ratio (rejects binary/table-heavy content)
    3. Mean word length check (rejects lists of codes/URLs)
    4. Short line ratio (rejects stub-like content)

No external models required — all heuristics are pure Python.
Language detection is not applied for v0 (English-only sources).
"""

import json
import logging
from pathlib import Path

import zstandard as zstd

log = logging.getLogger("openandarax.data.filter")

# Default thresholds
DEFAULT_MIN_LENGTH = 200          # Minimum characters
DEFAULT_MIN_ALPHA_RATIO = 0.6     # At least 60% alphabetic characters
DEFAULT_MIN_MEAN_WORD_LEN = 3.0   # Average word must be at least 3 chars
DEFAULT_MAX_SHORT_LINE_RATIO = 0.7  # No more than 70% of lines under 30 chars


def passes_quality(
    text: str,
    min_length: int = DEFAULT_MIN_LENGTH,
    min_alpha_ratio: float = DEFAULT_MIN_ALPHA_RATIO,
    min_mean_word_len: float = DEFAULT_MIN_MEAN_WORD_LEN,
    max_short_line_ratio: float = DEFAULT_MAX_SHORT_LINE_RATIO,
) -> bool:
    """Check whether a document passes all quality filters.

    Returns True if the document should be kept, False if it should be dropped.
    """
    # 1. Minimum length
    if len(text) < min_length:
        return False

    # 2. Alphabetic ratio
    alpha_count = sum(1 for c in text if c.isalpha())
    if alpha_count / len(text) < min_alpha_ratio:
        return False

    # 3. Mean word length
    words = text.split()
    if not words:
        return False
    mean_word_len = sum(len(w) for w in words) / len(words)
    if mean_word_len < min_mean_word_len:
        return False

    # 4. Short line ratio (signals list/stub content)
    lines = text.split("\n")
    if len(lines) > 3:
        short_lines = sum(1 for line in lines if len(line.strip()) < 30)
        if short_lines / len(lines) > max_short_line_ratio:
            return False

    return True


def run(input_dir: Path, output_dir: Path, config: dict | None = None) -> list[Path]:
    """Filter all JSONL shards in input_dir, write passing docs to output_dir.

    Args:
        input_dir: Directory containing .jsonl.zst shard files.
        output_dir: Directory to write filtered .jsonl.zst shard files.
        config: Optional pipeline config with threshold overrides.

    Returns:
        List of paths to filtered shard files.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    shard_files = sorted(input_dir.glob("*.jsonl.zst"))

    if not shard_files:
        log.warning("No shards found in %s", input_dir)
        return []

    # Read thresholds from config, or use defaults
    cfg = config or {}
    min_length = cfg.get("min_doc_length", DEFAULT_MIN_LENGTH)

    output_paths = []
    total_kept = 0
    total_dropped = 0
    dctx = zstd.ZstdDecompressor()
    cctx = zstd.ZstdCompressor(level=3)

    for shard_path in shard_files:
        out_path = output_dir / shard_path.name
        output_paths.append(out_path)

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

                if passes_quality(doc["text"], min_length=min_length):
                    out_line = json.dumps(doc, ensure_ascii=False) + "\n"
                    writer.write(out_line.encode("utf-8"))
                    total_kept += 1
                else:
                    total_dropped += 1

            writer.close()

    log.info("Filtering: kept %d, dropped %d", total_kept, total_dropped)
    return output_paths


# ---------------------------------------------------------------------------
# End of filter.py
# ---------------------------------------------------------------------------
