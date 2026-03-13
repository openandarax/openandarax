# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Verify checksums of all built artifacts against their manifests."""

from pathlib import Path

from openandarax.utils import read_manifest, sha256_file


def run() -> int:
    """Verify all manifests in data/processed/ and data/tokenized/."""
    ok = True
    for manifest_dir in ["data/processed", "data/tokenized"]:
        manifest_path = Path(manifest_dir) / "manifest.json"
        if not manifest_path.exists():
            print(f"  SKIP  {manifest_path} (not found)")
            continue

        manifest = read_manifest(manifest_path)
        for entry in manifest.get("shards", []):
            fpath = Path(manifest_dir) / entry["filename"]
            if not fpath.exists():
                print(f"  MISS  {fpath}")
                ok = False
                continue
            actual = sha256_file(fpath)
            if actual != entry["sha256"]:
                print(f"  FAIL  {fpath} (expected {entry['sha256'][:16]}..., got {actual[:16]}...)")
                ok = False
            else:
                print(f"  OK    {fpath}")

    if ok:
        print("\nAll checksums verified.")
    else:
        print("\nChecksum verification FAILED.")
    return 0 if ok else 1
# ---------------------------------------------------------------------------
# End of verify.py
# ---------------------------------------------------------------------------
