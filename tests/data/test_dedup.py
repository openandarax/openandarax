# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Tests for deduplication module."""

from openandarax.data.pipeline.dedup import _make_minhash, _text_hash


def test_exact_hash_same_text():
    """Identical texts produce the same hash."""
    assert _text_hash("hello world") == _text_hash("hello world")


def test_exact_hash_whitespace_normalized():
    """Texts differing only in whitespace produce the same hash."""
    assert _text_hash("hello  world") == _text_hash("hello world")
    assert _text_hash("  hello world  ") == _text_hash("hello world")


def test_exact_hash_different_text():
    """Different texts produce different hashes."""
    assert _text_hash("hello world") != _text_hash("goodbye world")


def test_minhash_similar_texts():
    """Very similar texts have high Jaccard similarity via MinHash."""
    text1 = "The quick brown fox jumps over the lazy dog in the park today"
    text2 = "The quick brown fox jumps over the lazy dog in the garden today"
    mh1 = _make_minhash(text1, num_perm=128)
    mh2 = _make_minhash(text2, num_perm=128)
    # Similar texts should have high estimated Jaccard similarity
    assert mh1.jaccard(mh2) > 0.5


def test_minhash_different_texts():
    """Very different texts have low Jaccard similarity via MinHash."""
    text1 = "The quick brown fox jumps over the lazy dog in the park today"
    text2 = "Machine learning algorithms optimize parameters using gradient descent methods"
    mh1 = _make_minhash(text1, num_perm=128)
    mh2 = _make_minhash(text2, num_perm=128)
    # Different texts should have low similarity
    assert mh1.jaccard(mh2) < 0.3


# ---------------------------------------------------------------------------
# End of test_dedup.py
# ---------------------------------------------------------------------------
