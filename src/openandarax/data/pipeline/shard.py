# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Final sharding: split documents into fixed-size compressed shards.

After dedup, documents live in a single large shard. This stage re-splits
them into smaller shards of roughly equal uncompressed size, then writes
a manifest.json listing every shard with its SHA-256 checksum and
document count.

The manifest is the final artifact of the data pipeline and is used
downstream by the tokenizer to iterate over the corpus.
"""

import json
import logging
from pathlib import Path

import zstandard as zstd

from openandarax.utils import sha256_file, write_manifest

log = logging.getLogger("openandarax.data.shard")

# Default: ~256 MB uncompressed per shard
DEFAULT_SHARD_BYTES = 256 * 1024 * 1024


def run(
    input_dir: Path,
    output_dir: Path,
    config: dict | None = None,
) -> Path:
    """Split input shards into fixed-size output shards and write manifest.

    Args:
        input_dir: Directory containing .jsonl.zst files (from dedup stage).
        output_dir: Where to write final shards and manifest.json.
        config: Optional config dict; supports 'shard_bytes' override.

    Returns:
        Path to the manifest.json written.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    shard_files = sorted(input_dir.glob("*.jsonl.zst"))

    if not shard_files:
        log.warning("No shards found in %s", input_dir)
        return _write_empty_manifest(output_dir)

    cfg = config or {}
    shard_bytes = cfg.get("shard_bytes", DEFAULT_SHARD_BYTES)

    # Read all documents from input shards
    docs = list(_iter_docs(shard_files))
    log.info("Loaded %d documents for final sharding", len(docs))

    if not docs:
        return _write_empty_manifest(output_dir)

    # Write output shards
    manifest_entries = []
    shard_idx = 0
    current_bytes = 0
    current_lines: list[bytes] = []

    for doc in docs:
        line = json.dumps(doc, ensure_ascii=False).encode("utf-8") + b"\n"
        current_lines.append(line)
        current_bytes += len(line)

        if current_bytes >= shard_bytes:
            entry = _flush_shard(output_dir, shard_idx, current_lines)
            manifest_entries.append(entry)
            shard_idx += 1
            current_bytes = 0
            current_lines = []

    # Flush remaining docs
    if current_lines:
        entry = _flush_shard(output_dir, shard_idx, current_lines)
        manifest_entries.append(entry)

    manifest_path = output_dir / "manifest.json"
    write_manifest(manifest_path, manifest_entries)
    log.info(
        "Wrote %d shards and manifest to %s",
        len(manifest_entries),
        output_dir,
    )
    return manifest_path


def _iter_docs(shard_files: list[Path]):
    """Yield parsed JSON documents from compressed shard files."""
    dctx = zstd.ZstdDecompressor()
    for path in shard_files:
        with open(path, "rb") as f:
            reader = dctx.stream_reader(f)
            raw = reader.read().decode("utf-8")
            for line in raw.strip().split("\n"):
                if line:
                    yield json.loads(line)


def _flush_shard(
    output_dir: Path, shard_idx: int, lines: list[bytes]
) -> dict:
    """Write one compressed shard and return its manifest entry."""
    name = f"shard-{shard_idx:03d}.jsonl.zst"
    path = output_dir / name
    cctx = zstd.ZstdCompressor(level=3)
    with open(path, "wb") as f:
        writer = cctx.stream_writer(f)
        for line in lines:
            writer.write(line)
        writer.close()

    return {
        "file": name,
        "sha256": sha256_file(path),
        "documents": len(lines),
    }


def _write_empty_manifest(output_dir: Path) -> Path:
    """Write an empty manifest when there are no documents."""
    manifest_path = output_dir / "manifest.json"
    write_manifest(manifest_path, [])
    return manifest_path


# ---------------------------------------------------------------------------
# End of shard.py
# ---------------------------------------------------------------------------
