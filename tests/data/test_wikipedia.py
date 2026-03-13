# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Tests for Wikipedia source module.

Uses a tiny synthetic XML dump to test extraction without downloading
the real 22 GB dump file.
"""

import bz2
import json
from pathlib import Path

import zstandard as zstd

from openandarax.data.sources.wikipedia import _should_skip, _strip_markup, extract

# A minimal Wikipedia dump XML with 3 pages:
# 1. A normal article (should be extracted)
# 2. A redirect (should be skipped)
# 3. A disambiguation page (should be skipped)
SAMPLE_DUMP_XML = """\
<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.11/">
  <page>
    <title>Test Article</title>
    <id>1001</id>
    <revision>
      <text>This is a test article about '''OpenAndarax'''. It is a fully open
language model distribution. The project publishes the complete stack required
to build a language model from scratch. Every component is publicly auditable,
reproducible, and licensed for both commercial and non-commercial use.</text>
    </revision>
  </page>
  <page>
    <title>Old Name</title>
    <id>1002</id>
    <revision>
      <text>#REDIRECT [[Test Article]]</text>
    </revision>
  </page>
  <page>
    <title>Test Disambiguation</title>
    <id>1003</id>
    <revision>
      <text>'''Test''' may refer to:
* [[Test Article]]
* [[Another Test]]
{{disambiguation}}</text>
    </revision>
  </page>
</mediawiki>
"""


def _make_test_dump(tmp_path: Path) -> Path:
    """Create a bz2-compressed test dump file."""
    dump_path = tmp_path / "test-dump.xml.bz2"
    with bz2.open(dump_path, "wb") as f:
        f.write(SAMPLE_DUMP_XML.encode("utf-8"))
    return dump_path


def _read_shard(shard_path: Path) -> list[dict]:
    """Read all documents from a .jsonl.zst shard."""
    dctx = zstd.ZstdDecompressor()
    docs = []
    with open(shard_path, "rb") as f:
        reader = dctx.stream_reader(f)
        text = reader.read().decode("utf-8")
        for line in text.strip().split("\n"):
            if line:
                docs.append(json.loads(line))
    return docs


def test_extract_produces_shards(tmp_path):
    """Extract from a tiny dump produces at least one shard."""
    dump_path = _make_test_dump(tmp_path)
    output_dir = tmp_path / "extracted"
    shards = extract(dump_path, output_dir)
    assert len(shards) >= 1
    assert all(p.exists() for p in shards)


def test_extract_skips_redirects_and_disambiguation(tmp_path):
    """Only the real article is extracted — redirect and disambiguation are skipped."""
    dump_path = _make_test_dump(tmp_path)
    output_dir = tmp_path / "extracted"
    shards = extract(dump_path, output_dir)

    docs = []
    for shard in shards:
        docs.extend(_read_shard(shard))

    # Only the first article should pass (the other two are redirect/disambiguation)
    assert len(docs) == 1
    assert docs[0]["id"] == "wiki-en-1001"
    assert docs[0]["source"] == "wikipedia"
    assert docs[0]["license"] == "CC-BY-SA-3.0"


def test_extract_max_articles(tmp_path):
    """max_articles limits the number of extracted articles."""
    dump_path = _make_test_dump(tmp_path)
    output_dir = tmp_path / "extracted"
    # Even though there's only 1 valid article, this tests the limit path
    shards = extract(dump_path, output_dir, max_articles=1)
    docs = []
    for shard in shards:
        docs.extend(_read_shard(shard))
    assert len(docs) <= 1


def test_extract_document_schema(tmp_path):
    """Extracted documents have all required fields."""
    dump_path = _make_test_dump(tmp_path)
    output_dir = tmp_path / "extracted"
    shards = extract(dump_path, output_dir)

    for shard in shards:
        for doc in _read_shard(shard):
            assert "text" in doc
            assert "source" in doc
            assert "license" in doc
            assert "id" in doc
            assert len(doc["text"]) > 0


def test_should_skip_redirect():
    assert _should_skip("Test", "#REDIRECT [[Other]]") is True


def test_should_skip_disambiguation():
    assert _should_skip("Test", "some text {{disambiguation}}") is True


def test_should_skip_namespace():
    assert _should_skip("Wikipedia:About", "some text") is True
    assert _should_skip("User:Someone", "some text") is True


def test_should_not_skip_article():
    assert _should_skip("Normal Article", "Normal article text here.") is False


def test_strip_markup_bold():
    result = _strip_markup("This is '''bold''' text.")
    assert "bold" in result
    assert "'''" not in result


def test_strip_markup_link():
    result = _strip_markup("See [[Python (programming language)|Python]].")
    assert "Python" in result
    assert "[[" not in result


# ---------------------------------------------------------------------------
# End of test_wikipedia.py
# ---------------------------------------------------------------------------
