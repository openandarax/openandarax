"""Shared utilities: config loading, hashing, logging."""

import hashlib
import json
from pathlib import Path

import yaml


def load_config(path: str | Path) -> dict:
    """Load a YAML config file."""
    with open(path) as f:
        return yaml.safe_load(f)


def sha256_file(path: str | Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(output_path: Path, entries: list[dict]) -> None:
    """Write a manifest.json with shard metadata and checksums."""
    with open(output_path, "w") as f:
        json.dump({"shards": entries}, f, indent=2)


def read_manifest(path: Path) -> dict:
    """Read a manifest.json."""
    with open(path) as f:
        return json.load(f)
