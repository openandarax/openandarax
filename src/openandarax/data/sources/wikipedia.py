"""Wikipedia EN dump: download, extract, and clean to JSONL."""

# TODO: Implement in Step 2
# This module will:
# 1. Download the latest enwiki dump from dumps.wikimedia.org
# 2. Extract articles using mwparserfromhell
# 3. Clean markup, normalize unicode, strip boilerplate
# 4. Output JSONL shards with schema: {text, source, license, id}
