# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Document schema for the data pipeline.

Every document flowing through the pipeline uses this schema.
A document is one JSON line in a .jsonl.zst shard file.

Required fields:
    text     — The document text content.
    source   — Name of the data source (e.g., "wikipedia", "gutenberg").
    license  — SPDX license identifier (e.g., "CC-BY-SA-3.0").
    id       — Unique document identifier within the source.
"""

from dataclasses import dataclass

REQUIRED_FIELDS = {"text", "source", "license", "id"}


@dataclass
class Document:
    """A single document in the pipeline."""

    text: str
    source: str
    license: str
    id: str

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "source": self.source,
            "license": self.license,
            "id": self.id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Document":
        missing = REQUIRED_FIELDS - data.keys()
        if missing:
            raise ValueError(f"Missing required fields: {missing}")
        return cls(
            text=data["text"],
            source=data["source"],
            license=data["license"],
            id=data["id"],
        )


def validate(data: dict) -> list[str]:
    """Validate a document dict. Returns a list of error messages (empty = valid)."""
    errors = []

    for field in REQUIRED_FIELDS:
        if field not in data:
            errors.append(f"Missing required field: '{field}'")

    if "text" in data:
        if not isinstance(data["text"], str):
            errors.append(f"'text' must be a string, got {type(data['text']).__name__}")
        elif len(data["text"].strip()) == 0:
            errors.append("'text' is empty or whitespace-only")

    if "source" in data:
        if not isinstance(data["source"], str) or len(data["source"]) == 0:
            errors.append("'source' must be a non-empty string")

    if "license" in data:
        if not isinstance(data["license"], str) or len(data["license"]) == 0:
            errors.append("'license' must be a non-empty string")

    if "id" in data:
        if not isinstance(data["id"], str) or len(data["id"]) == 0:
            errors.append("'id' must be a non-empty string")

    return errors


# ---------------------------------------------------------------------------
# End of schema.py
# ---------------------------------------------------------------------------
