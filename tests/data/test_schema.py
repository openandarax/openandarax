# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Tests for the document schema."""

import pytest

from openandarax.data.schema import Document, validate


def test_document_roundtrip():
    """Create a document, convert to dict, convert back."""
    doc = Document(
        text="Hello world.",
        source="test",
        license="CC0-1.0",
        id="test-001",
    )
    d = doc.to_dict()
    assert d["text"] == "Hello world."
    assert d["source"] == "test"

    doc2 = Document.from_dict(d)
    assert doc2.text == doc.text
    assert doc2.id == doc.id


def test_from_dict_missing_field():
    """Missing a required field raises ValueError."""
    with pytest.raises(ValueError, match="Missing required fields"):
        Document.from_dict({"text": "hello", "source": "test"})


def test_validate_valid():
    """A valid document dict produces no errors."""
    d = {"text": "Some text.", "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "w-1"}
    assert validate(d) == []


def test_validate_missing_field():
    """Missing field is reported."""
    d = {"text": "Some text.", "source": "wikipedia"}
    errors = validate(d)
    assert any("license" in e for e in errors)
    assert any("id" in e for e in errors)


def test_validate_empty_text():
    """Empty text is reported."""
    d = {"text": "   ", "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "w-1"}
    errors = validate(d)
    assert any("empty" in e for e in errors)


def test_validate_wrong_type():
    """Non-string text is reported."""
    d = {"text": 123, "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "w-1"}
    errors = validate(d)
    assert any("string" in e for e in errors)


# ---------------------------------------------------------------------------
# End of test_schema.py
# ---------------------------------------------------------------------------
