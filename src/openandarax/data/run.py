# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Data pipeline entry point.

Orchestrates the full data pipeline for each enabled source:

    download → extract → clean → filter → dedup → shard → manifest

All intermediate artifacts are written to subdirectories under the
configured output paths. The final artifact is data/processed/manifest.json,
which the tokenizer reads to iterate over the corpus.
"""

import logging
import sys
from pathlib import Path

from openandarax.data.pipeline import clean, dedup, shard
from openandarax.data.pipeline import filter as quality_filter
from openandarax.data.sources import wikipedia
from openandarax.utils import load_config

log = logging.getLogger("openandarax.data")

# Source module registry: source name → module with download() and extract()
SOURCE_MODULES = {
    "wikipedia": wikipedia,
    # "gutenberg": gutenberg,  # TODO: Step 3
}


def run(config_path: str, sample: int = 0) -> int:
    """Run the full data pipeline: download, extract, clean, filter, dedup, shard.

    Args:
        config_path: Path to data config YAML (e.g. configs/data/v0.yaml).
        sample: If > 0, limit each source to this many documents (for testing).

    Returns:
        0 on success, 1 on error.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )

    config = load_config(config_path)
    output = config.get("output", {})
    pipeline_cfg = config.get("pipeline", {})

    root = Path.cwd()
    raw_dir = root / output.get("raw", "data/raw")
    extracted_dir = root / output.get("extracted", "data/extracted")
    cleaned_dir = root / output.get("cleaned", "data/cleaned")
    filtered_dir = root / output.get("filtered", "data/filtered")
    deduped_dir = root / output.get("deduped", "data/deduped")
    processed_dir = root / output.get("processed", "data/processed")

    # ── Stage 1: Download and extract each enabled source ──────────────
    sources = config.get("sources", {})
    any_enabled = False

    for source_name, source_cfg in sources.items():
        if not source_cfg.get("enabled", False):
            log.info("Source '%s' is disabled, skipping", source_name)
            continue

        if source_name not in SOURCE_MODULES:
            log.warning("Source '%s' has no module, skipping", source_name)
            continue

        any_enabled = True
        mod = SOURCE_MODULES[source_name]
        src_raw = raw_dir / source_name
        src_extracted = extracted_dir / source_name

        log.info("── %s: downloading ──", source_name)
        dump_path = mod.download(source_cfg, src_raw)

        log.info("── %s: extracting ──", source_name)
        mod.extract(dump_path, src_extracted, max_articles=sample)

    if not any_enabled:
        log.error("No sources enabled in config")
        return 1

    # ── Stage 2: Clean ─────────────────────────────────────────────────
    log.info("── Cleaning ──")
    for source_name in _enabled_sources(sources):
        clean.run(
            input_dir=extracted_dir / source_name,
            output_dir=cleaned_dir / source_name,
        )

    # ── Stage 3: Quality filter ────────────────────────────────────────
    log.info("── Filtering ──")
    for source_name in _enabled_sources(sources):
        quality_filter.run(
            input_dir=cleaned_dir / source_name,
            output_dir=filtered_dir / source_name,
            config=pipeline_cfg,
        )

    # ── Stage 4: Dedup (across all sources combined) ───────────────────
    #   Merge all filtered shards into one directory for cross-source dedup.
    log.info("── Deduplicating ──")
    merged_dir = filtered_dir / "_merged"
    _merge_shards(
        source_dirs=[filtered_dir / s for s in _enabled_sources(sources)],
        merged_dir=merged_dir,
    )
    dedup.run(
        input_dir=merged_dir,
        output_dir=deduped_dir,
        config=pipeline_cfg,
    )

    # ── Stage 5: Final shard + manifest ────────────────────────────────
    log.info("── Final sharding ──")
    manifest_path = shard.run(
        input_dir=deduped_dir,
        output_dir=processed_dir,
        config=pipeline_cfg,
    )

    log.info("✓ Pipeline complete. Manifest: %s", manifest_path)
    return 0


def _enabled_sources(sources: dict) -> list[str]:
    """Return names of enabled sources that have modules."""
    return [
        name
        for name, cfg in sources.items()
        if cfg.get("enabled", False) and name in SOURCE_MODULES
    ]


def _merge_shards(source_dirs: list[Path], merged_dir: Path) -> None:
    """Symlink all shard files from multiple source dirs into one flat dir.

    Uses symlinks to avoid copying data. Shard names are prefixed with the
    source name to prevent collisions.
    """
    merged_dir.mkdir(parents=True, exist_ok=True)
    for src_dir in source_dirs:
        if not src_dir.exists():
            continue
        source_name = src_dir.name
        for shard_file in sorted(src_dir.glob("*.jsonl.zst")):
            link_name = f"{source_name}-{shard_file.name}"
            link_path = merged_dir / link_name
            if link_path.exists():
                link_path.unlink()
            link_path.symlink_to(shard_file.resolve())


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the OpenAndarax data pipeline")
    parser.add_argument("--config", required=True, help="Path to data config YAML")
    parser.add_argument(
        "--sample",
        type=int,
        default=0,
        help="Limit each source to N documents (for testing)",
    )
    args = parser.parse_args()
    sys.exit(run(args.config, sample=args.sample))
# ---------------------------------------------------------------------------
# End of run.py
# ---------------------------------------------------------------------------
