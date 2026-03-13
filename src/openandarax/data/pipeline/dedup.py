# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Deduplication: exact and near-duplicate removal.

Two passes:
    1. Exact dedup — SHA-256 hash of normalized text. O(n) time and memory.
    2. Near dedup  — MinHash LSH (datasketch). Catches paraphrases and
       near-copies that differ only in whitespace, punctuation, or small edits.

Both passes run across all sources combined, so duplicates between
Wikipedia and Gutenberg (or future sources) are caught.
"""

import hashlib
import json
import logging
from pathlib import Path

import zstandard as zstd
from datasketch import MinHash, MinHashLSH

log = logging.getLogger("openandarax.data.dedup")

# Default MinHash settings
DEFAULT_NUM_PERM = 128
DEFAULT_THRESHOLD = 0.8
# Shingle size for MinHash (number of words per shingle)
SHINGLE_SIZE = 5


def _text_hash(text: str) -> str:
    """SHA-256 hash of whitespace-normalized text for exact dedup."""
    normalized = " ".join(text.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _make_minhash(text: str, num_perm: int = DEFAULT_NUM_PERM) -> MinHash:
    """Create a MinHash signature from word-level shingles."""
    words = text.lower().split()
    mh = MinHash(num_perm=num_perm)
    for i in range(max(1, len(words) - SHINGLE_SIZE + 1)):
        shingle = " ".join(words[i : i + SHINGLE_SIZE])
        mh.update(shingle.encode("utf-8"))
    return mh


def run(
    input_dir: Path,
    output_dir: Path,
    config: dict | None = None,
) -> list[Path]:
    """Deduplicate all JSONL shards from input_dir, write to output_dir.

    Runs exact dedup first (fast), then near-dedup via MinHash LSH.

    Args:
        input_dir: Directory containing .jsonl.zst shard files.
        output_dir: Directory to write deduplicated .jsonl.zst shard files.
        config: Optional config with 'num_perm' and 'threshold' overrides.

    Returns:
        List of paths to output shard files.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    shard_files = sorted(input_dir.glob("*.jsonl.zst"))

    if not shard_files:
        log.warning("No shards found in %s", input_dir)
        return []

    cfg = config or {}
    dedup_cfg = cfg.get("dedup", {})
    num_perm = dedup_cfg.get("num_perm", DEFAULT_NUM_PERM)
    threshold = dedup_cfg.get("threshold", DEFAULT_THRESHOLD)

    # Pass 1: Load all docs, exact dedup by hash
    log.info("Pass 1: exact dedup (hash-based)")
    seen_hashes: set[str] = set()
    docs: list[dict] = []

    dctx = zstd.ZstdDecompressor()
    for shard_path in shard_files:
        with open(shard_path, "rb") as f:
            reader = dctx.stream_reader(f)
            raw = reader.read().decode("utf-8")
            for line in raw.strip().split("\n"):
                if not line:
                    continue
                doc = json.loads(line)
                h = _text_hash(doc["text"])
                if h not in seen_hashes:
                    seen_hashes.add(h)
                    docs.append(doc)

    exact_dupes = len(seen_hashes)  # for logging context
    log.info("After exact dedup: %d unique documents (from %d hashes)", len(docs), exact_dupes)

    # Pass 2: Near-dedup via MinHash LSH
    log.info("Pass 2: near-dedup (MinHash LSH, threshold=%.2f)", threshold)
    lsh = MinHashLSH(threshold=threshold, num_perm=num_perm)
    keep_indices: list[int] = []

    for i, doc in enumerate(docs):
        mh = _make_minhash(doc["text"], num_perm=num_perm)
        # Check if any similar document already exists
        result = lsh.query(mh)
        if not result:
            # No near-duplicate found — keep this document
            lsh.insert(str(i), mh)
            keep_indices.append(i)

    near_dupes = len(docs) - len(keep_indices)
    log.info("Near-dedup removed %d documents, keeping %d", near_dupes, len(keep_indices))

    # Write output shards
    cctx = zstd.ZstdCompressor(level=3)
    out_path = output_dir / "shard-000.jsonl.zst"
    with open(out_path, "wb") as fout:
        writer = cctx.stream_writer(fout)
        for i in keep_indices:
            line = json.dumps(docs[i], ensure_ascii=False) + "\n"
            writer.write(line.encode("utf-8"))
        writer.close()

    log.info("Wrote deduplicated output to %s", out_path)
    return [out_path]


# ---------------------------------------------------------------------------
# End of dedup.py
# ---------------------------------------------------------------------------
