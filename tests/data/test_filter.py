# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Tests for quality filtering module."""

from openandarax.data.pipeline.filter import passes_quality


def test_passes_good_document():
    """A normal English paragraph passes all filters."""
    text = (
        "OpenAndarax is an open source project that publishes the complete "
        "stack required to build a language model from scratch. Every component "
        "is publicly auditable, reproducible, and licensed for both commercial "
        "and non-commercial use. The goal is not to produce a frontier model."
    )
    assert passes_quality(text) is True


def test_rejects_too_short():
    """Documents shorter than min_length are rejected."""
    assert passes_quality("Hello world.", min_length=200) is False


def test_rejects_low_alpha_ratio():
    """Documents with mostly non-alphabetic content are rejected."""
    # Mostly numbers and symbols
    text = "12345 67890 !!!! @@@@@ ##### $$$$$ " * 20
    assert passes_quality(text, min_length=10) is False


def test_rejects_short_mean_word_length():
    """Documents with very short average words are rejected."""
    # Lots of single-character "words"
    text = "a b c d e f g h i j k l m n o p q r s t u v w " * 20
    assert passes_quality(text, min_length=10, min_alpha_ratio=0.5) is False


def test_rejects_high_short_line_ratio():
    """Documents where most lines are very short are rejected."""
    # Looks like a list or table of contents
    lines = ["item\n"] * 50
    text = "".join(lines)
    assert passes_quality(text, min_length=10, min_alpha_ratio=0.5) is False


def test_empty_text():
    """Empty text is rejected."""
    assert passes_quality("") is False


def test_custom_min_length():
    """Custom min_length threshold is respected."""
    text = "Short but valid text here with enough alpha characters in it ok."
    assert passes_quality(text, min_length=10) is True
    assert passes_quality(text, min_length=10000) is False


# ---------------------------------------------------------------------------
# End of test_filter.py
# ---------------------------------------------------------------------------
