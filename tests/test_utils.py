# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Tests for shared utilities."""

import tempfile

from openandarax.utils import read_manifest, sha256_file, write_manifest


def test_sha256_file():
    with tempfile.NamedTemporaryFile(mode="wb", delete=False, suffix=".bin") as f:
        f.write(b"hello openandarax")
        f.flush()
        digest = sha256_file(f.name)
    assert len(digest) == 64  # SHA-256 hex digest


def test_manifest_roundtrip(tmp_path):
    entries = [
        {"filename": "shard-000.jsonl.zst", "docs": 1000, "sha256": "abc123"},
        {"filename": "shard-001.jsonl.zst", "docs": 950, "sha256": "def456"},
    ]
    manifest_path = tmp_path / "manifest.json"
    write_manifest(manifest_path, entries)

    loaded = read_manifest(manifest_path)
    assert len(loaded["shards"]) == 2
    assert loaded["shards"][0]["filename"] == "shard-000.jsonl.zst"
# ---------------------------------------------------------------------------
# End of test_utils.py
# ---------------------------------------------------------------------------
