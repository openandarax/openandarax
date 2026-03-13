# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Shared utilities: config loading, hashing, logging, downloading."""

import hashlib
import json
import logging
from pathlib import Path

import requests
import yaml
from tqdm import tqdm

log = logging.getLogger("openandarax")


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


def download_file(url: str, dest: Path, desc: str | None = None) -> Path:
    """Download a file with progress bar and resume support.

    If the file already exists and matches the expected size from the server,
    the download is skipped. Partial downloads are resumed automatically.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)

    # Check if we can resume a partial download
    existing_size = dest.stat().st_size if dest.exists() else 0
    headers = {"Range": f"bytes={existing_size}-"} if existing_size > 0 else {}

    response = requests.get(url, headers=headers, stream=True, timeout=30)
    response.raise_for_status()

    # If server returns 416, file is already complete
    if response.status_code == 416:
        log.info("File already fully downloaded: %s", dest)
        return dest

    # Total size from Content-Range or Content-Length
    if response.status_code == 206:
        # Partial content — resuming
        total = int(response.headers.get("Content-Range", "").split("/")[-1])
    else:
        total = int(response.headers.get("Content-Length", 0))
        existing_size = 0  # Server doesn't support resume, start fresh

    # Skip if file is already complete
    if existing_size > 0 and existing_size >= total:
        log.info("File already downloaded: %s", dest)
        return dest

    mode = "ab" if existing_size > 0 else "wb"
    desc = desc or dest.name

    with (
        open(dest, mode) as f,
        tqdm(total=total, initial=existing_size, unit="B", unit_scale=True, desc=desc) as pbar,
    ):
        for chunk in response.iter_content(chunk_size=1 << 20):
            f.write(chunk)
            pbar.update(len(chunk))

    return dest
# ---------------------------------------------------------------------------
# End of utils.py
# ---------------------------------------------------------------------------
