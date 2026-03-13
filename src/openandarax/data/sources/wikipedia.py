# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Wikipedia EN dump: download and extract to JSONL.

This module handles two tasks:
1. Download the Wikipedia dump file (XML, bz2 compressed).
2. Extract articles from the dump into JSONL shards.

Each article becomes one Document with:
    text    = plain text (MediaWiki markup stripped)
    source  = "wikipedia"
    license = "CC-BY-SA-3.0"
    id      = "wiki-en-{page_id}"
"""

import bz2
import json
import logging
import xml.etree.ElementTree as ET
from pathlib import Path

import mwparserfromhell
import zstandard as zstd

from openandarax.data.schema import Document
from openandarax.utils import download_file

log = logging.getLogger("openandarax.data.wikipedia")

# Wikipedia dump URL template. "latest" resolves to the most recent dump.
DUMP_URL = "https://dumps.wikimedia.org/enwiki/latest/enwiki-latest-pages-articles.xml.bz2"

# XML namespace used in Wikipedia dumps
NAMESPACE = "http://www.mediawiki.org/xml/export-0.11/"

# MediaWiki namespaces to skip (non-article pages)
SKIP_NAMESPACES = {
    "Wikipedia", "User", "Talk", "User talk", "Wikipedia talk",
    "File", "File talk", "MediaWiki", "MediaWiki talk",
    "Template", "Template talk", "Help", "Help talk",
    "Category", "Category talk", "Portal", "Portal talk",
    "Draft", "Draft talk", "Module", "Module talk",
}

# Documents per output shard
SHARD_SIZE = 50_000


def download(config: dict, output_dir: Path) -> Path:
    """Download the Wikipedia dump.

    Args:
        config: Source config from data/v0.yaml.
        output_dir: Directory to save the dump file.

    Returns:
        Path to the downloaded dump file.
    """
    url = config.get("url", DUMP_URL)
    dest = output_dir / "enwiki-latest-pages-articles.xml.bz2"
    log.info("Downloading Wikipedia dump from %s", url)
    download_file(url, dest, desc="Wikipedia dump")
    return dest


def extract(dump_path: Path, output_dir: Path, max_articles: int = 0) -> list[Path]:
    """Extract articles from a Wikipedia dump into JSONL shards.

    Streams the XML to keep memory usage low. Each article is parsed with
    mwparserfromhell to strip MediaWiki markup.

    Args:
        dump_path: Path to the .xml.bz2 dump file.
        output_dir: Directory to write .jsonl.zst shards.
        max_articles: Stop after this many articles (0 = no limit).

    Returns:
        List of paths to the output shard files.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    shard_paths = []
    shard_num = 0
    docs_in_shard = 0
    total_articles = 0
    writer = _open_shard_writer(output_dir, shard_num)
    shard_paths.append(_shard_path(output_dir, shard_num))

    log.info("Extracting articles from %s", dump_path)

    for page_id, title, text in _iter_pages(dump_path):
        # Skip non-article pages
        if _should_skip(title, text):
            continue

        # Strip MediaWiki markup to get plain text
        plain_text = _strip_markup(text)
        if not plain_text or len(plain_text.strip()) < 100:
            continue

        doc = Document(
            text=plain_text,
            source="wikipedia",
            license="CC-BY-SA-3.0",
            id=f"wiki-en-{page_id}",
        )
        line = json.dumps(doc.to_dict(), ensure_ascii=False) + "\n"
        writer.write(line.encode("utf-8"))
        docs_in_shard += 1
        total_articles += 1

        # Rotate shard when full
        if docs_in_shard >= SHARD_SIZE:
            writer.close()
            shard_num += 1
            docs_in_shard = 0
            writer = _open_shard_writer(output_dir, shard_num)
            shard_paths.append(_shard_path(output_dir, shard_num))

        # Respect max_articles limit (for testing / sampling)
        if max_articles > 0 and total_articles >= max_articles:
            break

    writer.close()

    # Remove empty last shard if no docs were written to it
    if docs_in_shard == 0 and shard_num > 0:
        shard_paths[-1].unlink(missing_ok=True)
        shard_paths.pop()

    log.info("Extracted %d articles into %d shards", total_articles, len(shard_paths))
    return shard_paths


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _shard_path(output_dir: Path, shard_num: int) -> Path:
    return output_dir / f"shard-{shard_num:03d}.jsonl.zst"


def _open_shard_writer(output_dir: Path, shard_num: int):
    """Open a zstd-compressed file writer for a shard."""
    path = _shard_path(output_dir, shard_num)
    cctx = zstd.ZstdCompressor(level=3)
    fh = open(path, "wb")  # noqa: SIM115
    return cctx.stream_writer(fh)


def _iter_pages(dump_path: Path):
    """Stream pages from a Wikipedia XML dump.

    Yields (page_id, title, wikitext) tuples. Uses iterparse to avoid
    loading the entire XML into memory.
    """
    with bz2.open(dump_path, "rb") as f:
        context = ET.iterparse(f, events=("end",))

        page_id = None
        title = None
        text = None

        for _event, elem in context:
            tag = elem.tag.replace(f"{{{NAMESPACE}}}", "")

            if tag == "title":
                title = elem.text or ""
            elif tag == "id" and page_id is None:
                # First <id> inside <page> is the page ID
                page_id = elem.text or ""
            elif tag == "text":
                text = elem.text or ""
            elif tag == "page":
                if page_id and title and text:
                    yield page_id, title, text
                # Reset for next page
                page_id = None
                title = None
                text = None
                # Free memory — critical for large dumps
                elem.clear()


def _should_skip(title: str, text: str) -> bool:
    """Decide whether to skip this page."""
    # Skip pages in non-article namespaces
    if ":" in title:
        prefix = title.split(":")[0]
        if prefix in SKIP_NAMESPACES:
            return True

    # Skip redirects
    if text.strip().upper().startswith("#REDIRECT"):
        return True

    # Skip disambiguation pages
    if "{{disambiguation}}" in text.lower():
        return True

    return False


def _strip_markup(wikitext: str) -> str:
    """Convert MediaWiki markup to plain text using mwparserfromhell."""
    try:
        parsed = mwparserfromhell.parse(wikitext)
        return parsed.strip_code(normalize=True, collapse=True)
    except Exception:
        # If parsing fails, skip this article rather than crash
        log.debug("Failed to parse wikitext, skipping")
        return ""


# ---------------------------------------------------------------------------
# End of wikipedia.py
# ---------------------------------------------------------------------------
