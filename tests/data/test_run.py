# SPDX-License-Identifier: Apache-2.0
"""Tests for the data pipeline runner (src/openandarax/data/run.py)."""

import json
from pathlib import Path
from unittest.mock import patch

import yaml
import zstandard as zstd

from openandarax.data.run import run


def _write_config(path: Path, sources: dict, output: dict) -> Path:
    """Write a minimal data config YAML."""
    cfg = {
        "version": "test",
        "sources": sources,
        "pipeline": {
            "min_doc_length": 50,
            "dedup": {"num_perm": 16, "threshold": 0.8},
        },
        "output": output,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        yaml.dump(cfg, f)
    return path


def _write_shard(path: Path, docs: list[dict]) -> None:
    """Write docs to a .jsonl.zst file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    cctx = zstd.ZstdCompressor(level=3)
    with open(path, "wb") as f:
        writer = cctx.stream_writer(f)
        for doc in docs:
            writer.write(json.dumps(doc, ensure_ascii=False).encode("utf-8") + b"\n")
        writer.close()


def _read_shard(path: Path) -> list[dict]:
    """Read all docs from a .jsonl.zst file."""
    dctx = zstd.ZstdDecompressor()
    with open(path, "rb") as f:
        raw = dctx.stream_reader(f).read().decode("utf-8")
        return [json.loads(line) for line in raw.strip().split("\n") if line]


def _fake_download(config, output_dir):
    """Fake download that creates a dummy file."""
    output_dir.mkdir(parents=True, exist_ok=True)
    dummy = output_dir / "dump.xml.bz2"
    dummy.write_text("dummy")
    return dummy


def _fake_extract(dump_path, output_dir, max_articles=0):
    """Fake extract that writes pre-made docs to a shard."""
    docs = [
        {"text": "This is a long enough article about science and research. " * 10,
         "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "wiki-en-1"},
        {"text": "Another substantial article about mathematics and physics. " * 10,
         "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "wiki-en-2"},
        {"text": "A third document on history and culture of the world. " * 10,
         "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "wiki-en-3"},
        # This one is too short — should be filtered
        {"text": "Stub.", "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "wiki-en-4"},
        # Exact duplicate of doc 1 — should be deduped
        {"text": "This is a long enough article about science and research. " * 10,
         "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "wiki-en-5"},
    ]
    if max_articles > 0:
        docs = docs[:max_articles]
    _write_shard(output_dir / "shard-000.jsonl.zst", docs)
    return [output_dir / "shard-000.jsonl.zst"]


def test_pipeline_end_to_end(tmp_path):
    """Full pipeline: extract → clean → filter → dedup → shard → manifest."""
    output = {
        "raw": str(tmp_path / "raw"),
        "extracted": str(tmp_path / "extracted"),
        "cleaned": str(tmp_path / "cleaned"),
        "filtered": str(tmp_path / "filtered"),
        "deduped": str(tmp_path / "deduped"),
        "processed": str(tmp_path / "processed"),
    }
    sources = {
        "wikipedia": {"enabled": True, "language": "en"},
    }
    config_path = _write_config(tmp_path / "config.yaml", sources, output)

    with (
        patch("openandarax.data.run.wikipedia.download", side_effect=_fake_download),
        patch("openandarax.data.run.wikipedia.extract", side_effect=_fake_extract),
    ):
        result = run(str(config_path))

    assert result == 0

    # Manifest should exist
    manifest_path = tmp_path / "processed" / "manifest.json"
    assert manifest_path.exists()
    with open(manifest_path) as f:
        manifest = json.load(f)

    # 5 input docs → 1 filtered (stub) → 1 deduped (exact dup) → 3 kept
    total_docs = sum(e["documents"] for e in manifest["shards"])
    assert total_docs == 3

    # Verify shard files exist
    for entry in manifest["shards"]:
        shard_path = tmp_path / "processed" / entry["file"]
        assert shard_path.exists()


def test_pipeline_no_sources_enabled(tmp_path):
    """Pipeline returns error if no sources are enabled."""
    sources = {"wikipedia": {"enabled": False}}
    output = {"processed": str(tmp_path / "processed")}
    config_path = _write_config(tmp_path / "config.yaml", sources, output)

    result = run(str(config_path))
    assert result == 1


def test_pipeline_with_sample_flag(tmp_path):
    """Sample flag limits extraction to N documents."""
    output = {
        "raw": str(tmp_path / "raw"),
        "extracted": str(tmp_path / "extracted"),
        "cleaned": str(tmp_path / "cleaned"),
        "filtered": str(tmp_path / "filtered"),
        "deduped": str(tmp_path / "deduped"),
        "processed": str(tmp_path / "processed"),
    }
    sources = {"wikipedia": {"enabled": True}}
    config_path = _write_config(tmp_path / "config.yaml", sources, output)

    extract_calls = []

    def _tracking_extract(dump_path, output_dir, max_articles=0):
        extract_calls.append(max_articles)
        return _fake_extract(dump_path, output_dir, max_articles=max_articles)

    with (
        patch("openandarax.data.run.wikipedia.download", side_effect=_fake_download),
        patch("openandarax.data.run.wikipedia.extract", side_effect=_tracking_extract),
    ):
        result = run(str(config_path), sample=2)

    assert result == 0
    # Verify extract was called with sample limit
    assert extract_calls == [2]
