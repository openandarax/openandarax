# Data Card — OpenAndarax v0

## Overview

This document describes the training corpus used by OpenAndarax v0.

**Status:** Not yet built. This card will be populated when the data pipeline produces its first release.

## Sources

| Source | License | Language | Redistributable |
|--------|---------|----------|-----------------|
| English Wikipedia | CC BY-SA 3.0 | English | Yes |
| Project Gutenberg | Public Domain | English | Yes |

## Processing Pipeline

Each source passes through the following stages:

1. **Download** — Fetch raw data from official mirrors
2. **Extract** — Parse source format into plain text JSONL
3. **Clean** — Normalize unicode, strip markup and boilerplate
4. **Filter** — Language detection, minimum length, quality heuristics
5. **Dedup** — Exact and near-duplicate removal across all sources

## Schema

Every document in the processed corpus follows this JSONL schema:

```json
{"text": "...", "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "wiki-en-12345"}
```

## Integrity

All shards are accompanied by:
- `manifest.json` with document counts, byte sizes, and SHA-256 checksums
- This data card documenting provenance and processing decisions

## Known Limitations

To be documented after first data build.

## PII and Safety

- Email and phone number patterns are scanned and redacted during cleaning.
- No further content filtering is applied to the base corpus for v0.
- Users should apply their own safety filtering for downstream applications.

## Contact

For data-related questions or takedown requests, open an issue on the project repository.
