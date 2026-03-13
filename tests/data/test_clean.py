# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Tests for text cleaning module."""

from openandarax.data.pipeline.clean import clean_text


def test_unicode_normalization():
    """NFC normalization combines decomposed characters."""
    # e + combining accent -> single accented character
    decomposed = "caf\u0065\u0301"
    result = clean_text(decomposed)
    assert "\u00e9" in result  # é as single codepoint


def test_html_entities():
    """HTML entities are decoded."""
    assert "&" in clean_text("Tom &amp; Jerry")
    assert "<" in clean_text("a &lt; b")
    assert ">" in clean_text("a &gt; b")


def test_control_characters_removed():
    """Control characters are stripped, but newlines and tabs preserved."""
    text = "hello\x00world\x01\nline two\ttab"
    result = clean_text(text)
    assert "\x00" not in result
    assert "\x01" not in result
    assert "\n" in result
    assert "\t" not in result  # tabs are collapsed to spaces by space normalization


def test_whitespace_collapse():
    """Multiple spaces are collapsed to one."""
    result = clean_text("hello    world")
    assert result == "hello world"


def test_newline_collapse():
    """More than 2 consecutive newlines are collapsed to 2."""
    result = clean_text("paragraph one\n\n\n\n\nparagraph two")
    assert "\n\n\n" not in result
    assert "paragraph one\n\nparagraph two" == result


def test_strip():
    """Leading and trailing whitespace is stripped."""
    result = clean_text("  hello world  ")
    assert result == "hello world"


def test_empty_input():
    """Empty string returns empty string."""
    assert clean_text("") == ""
    assert clean_text("   ") == ""


# ---------------------------------------------------------------------------
# End of test_clean.py
# ---------------------------------------------------------------------------
