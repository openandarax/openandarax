# SPDX-License-Identifier: Apache-2.0
"""Tests for src/openandarax/data/pipeline/shard.py."""

import json

import zstandard as zstd

from openandarax.data.pipeline import shard


def _make_shard(path, docs):
    """Helper: write a .jsonl.zst file from a list of dicts."""
    cctx = zstd.ZstdCompressor(level=3)
    with open(path, "wb") as f:
        writer = cctx.stream_writer(f)
        for doc in docs:
            writer.write(json.dumps(doc, ensure_ascii=False).encode("utf-8") + b"\n")
        writer.close()


def _read_shard(path):
    """Helper: read all docs from a .jsonl.zst file."""
    dctx = zstd.ZstdDecompressor()
    with open(path, "rb") as f:
        raw = dctx.stream_reader(f).read().decode("utf-8")
        return [json.loads(line) for line in raw.strip().split("\n") if line]


def test_single_shard(tmp_path):
    """All docs fit in one shard — verify output + manifest."""
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()

    docs = [
        {"text": f"Document number {i}.", "source": "test", "license": "MIT", "id": str(i)}
        for i in range(5)
    ]
    _make_shard(in_dir / "shard-000.jsonl.zst", docs)

    manifest_path = shard.run(in_dir, out_dir)

    assert manifest_path.name == "manifest.json"
    with open(manifest_path) as f:
        manifest = json.load(f)

    assert len(manifest["shards"]) == 1
    entry = manifest["shards"][0]
    assert entry["file"] == "shard-000.jsonl.zst"
    assert entry["documents"] == 5
    assert len(entry["sha256"]) == 64  # valid hex SHA-256

    # Verify docs round-trip
    output_docs = _read_shard(out_dir / entry["file"])
    assert output_docs == docs


def test_multiple_shards(tmp_path):
    """With a tiny shard_bytes, docs are split across multiple shards."""
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()

    docs = [
        {"text": f"Document {i} " * 50, "source": "test", "license": "MIT", "id": str(i)}
        for i in range(10)
    ]
    _make_shard(in_dir / "shard-000.jsonl.zst", docs)

    # Force very small shards (100 bytes uncompressed)
    manifest_path = shard.run(in_dir, out_dir, config={"shard_bytes": 100})

    with open(manifest_path) as f:
        manifest = json.load(f)

    assert len(manifest["shards"]) > 1

    # Verify total document count matches
    total_docs = sum(e["documents"] for e in manifest["shards"])
    assert total_docs == 10

    # Verify all documents are present and in order
    all_output = []
    for entry in manifest["shards"]:
        all_output.extend(_read_shard(out_dir / entry["file"]))
    assert all_output == docs


def test_empty_input(tmp_path):
    """Empty input dir produces an empty manifest."""
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()

    manifest_path = shard.run(in_dir, out_dir)

    with open(manifest_path) as f:
        manifest = json.load(f)

    assert manifest["shards"] == []


def test_manifest_checksums_are_valid(tmp_path):
    """Each shard's SHA-256 in the manifest should match the actual file."""
    from openandarax.utils import sha256_file

    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()

    docs = [
        {"text": f"Checksum test doc {i}.", "source": "s", "license": "L", "id": str(i)}
        for i in range(3)
    ]
    _make_shard(in_dir / "shard-000.jsonl.zst", docs)

    manifest_path = shard.run(in_dir, out_dir)
    with open(manifest_path) as f:
        manifest = json.load(f)

    for entry in manifest["shards"]:
        actual = sha256_file(out_dir / entry["file"])
        assert actual == entry["sha256"], f"Checksum mismatch for {entry['file']}"


def test_multiple_input_shards(tmp_path):
    """Documents from multiple input shards are merged correctly."""
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()

    batch_a = [{"text": "Alpha.", "source": "a", "license": "L", "id": "a0"}]
    batch_b = [{"text": "Beta.", "source": "b", "license": "L", "id": "b0"}]
    _make_shard(in_dir / "shard-000.jsonl.zst", batch_a)
    _make_shard(in_dir / "shard-001.jsonl.zst", batch_b)

    manifest_path = shard.run(in_dir, out_dir)
    with open(manifest_path) as f:
        manifest = json.load(f)

    total_docs = sum(e["documents"] for e in manifest["shards"])
    assert total_docs == 2
