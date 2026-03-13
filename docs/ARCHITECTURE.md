# OpenAndarax - Project Architecture

> Last updated: 2026-03-12 (after Step 2 - Data Pipeline)
>
> This document is the single source of truth for the project's structure.
> Read it before writing code. Update it when you add or move files.

---

## Quick orientation

OpenAndarax is a five-stage pipeline that turns raw public-domain text into
a trained language model and evaluation report.  Every artifact - data,
tokenizer, model weights, evaluation scores - is reproducible from source
with a single command:

```
make all        # runs: data → tokenizer → train → eval → verify
```

The codebase lives in `src/openandarax/`, tests mirror it under `tests/`,
and every stage is driven by a YAML config under `configs/`.

---

## Directory tree

```
openandarax/
│
├── src/openandarax/              # All source code
│   ├── __init__.py               # Package root, __version__
│   ├── cli.py                    # CLI entry point (openandarax command)
│   ├── utils.py                  # Shared helpers: config, hashing, download
│   ├── verify.py                 # Checksum verification against manifests
│   │
│   ├── data/                     # ── Stage 1: Data Pipeline ──
│   │   ├── __init__.py
│   │   ├── run.py                # Pipeline orchestrator (download → shard)
│   │   ├── schema.py             # Document dataclass - the pipeline's contract
│   │   │
│   │   ├── sources/              # One module per data source
│   │   │   ├── __init__.py
│   │   │   ├── wikipedia.py      # ✅ Wikipedia EN dump: download + extract
│   │   │   └── gutenberg.py      # 🔲 Project Gutenberg (stub, Step 3)
│   │   │
│   │   ├── pipeline/             # Processing stages (source-agnostic)
│   │   │   ├── __init__.py
│   │   │   ├── clean.py          # ✅ Unicode/whitespace/HTML normalization
│   │   │   ├── filter.py         # ✅ Quality heuristics (length, alpha, etc.)
│   │   │   ├── dedup.py          # ✅ Exact-hash + MinHash LSH near-dedup
│   │   │   └── shard.py          # ✅ Split into compressed shards + manifest
│   │   │
│   │   └── checks/               # 🔲 Automated quality checks (PII, license)
│   │       └── __init__.py
│   │
│   ├── tokenizer/                # ── Stage 2: Tokenizer ──
│   │   ├── __init__.py
│   │   └── run.py                # 🔲 BPE training + corpus encoding (stub)
│   │
│   ├── model/                    # ── Stage 3: Model ──
│   │   ├── __init__.py
│   │   └── transformer.py        # 🔲 GPT-2-style transformer (stub, has config)
│   │
│   ├── train/                    # ── Stage 4: Training ──
│   │   ├── __init__.py
│   │   └── run.py                # 🔲 Training loop (stub)
│   │
│   └── eval/                     # ── Stage 5: Evaluation ──
│       ├── __init__.py
│       └── run.py                # 🔲 lm-evaluation-harness benchmarks (stub)
│
├── tests/                        # Tests mirror the src/ layout
│   ├── test_utils.py             # Tests for utils.py (sha256, manifest)
│   ├── data/
│   │   ├── test_data_pipeline.py # Config loading + schema sanity
│   │   ├── test_schema.py        # Document dataclass roundtrip + validation
│   │   ├── test_wikipedia.py     # Wikipedia extract with synthetic XML dump
│   │   ├── test_clean.py         # Cleaning rules (unicode, HTML, whitespace)
│   │   ├── test_filter.py        # Quality heuristic accept/reject
│   │   ├── test_dedup.py         # Exact hash + MinHash similarity
│   │   ├── test_shard.py         # Shard splitting + manifest checksums
│   │   └── test_run.py           # Full pipeline (mocked download/extract)
│   ├── model/
│   │   └── test_model.py         # Config loading (placeholder)
│   ├── eval/
│   │   └── test_eval.py          # Config loading (placeholder)
│   └── train/
│       └── test_train.py         # Config loading (placeholder)
│
├── configs/                      # YAML configuration (one per stage)
│   ├── data/v0.yaml              # Data sources, pipeline thresholds, output dirs
│   ├── tokenizer/v0.yaml         # BPE vocab size, special tokens, seed
│   ├── model/125m.yaml           # Architecture: 12 layers, 768 dim, RoPE, SwiGLU
│   ├── train/v0-1gpu.yaml        # Training recipe: AdamW, cosine LR, bfloat16
│   └── eval/v0.yaml              # Benchmarks: HellaSwag, ARC-Easy, PIQA, etc.
│
├── docs/                         # Documentation
│   ├── ARCHITECTURE.md           # ← You are here
│   ├── DATA_CARD.md              # Dataset provenance card (template)
│   ├── MODEL_CARD.md             # Model card (template)
│   └── plan/                     # Internal planning notes (gitignored)
│       └── phase2.md
│
├── .github/workflows/
│   └── ci.yml                    # GitHub Actions: ruff lint + pytest (3.11, 3.12)
│
├── Containerfile                 # Podman/Docker reproducible build environment
├── Makefile                      # Top-level: make all / make data / make test ...
├── pyproject.toml                # Python package, deps, ruff + pytest config
├── LICENSE                       # Apache 2.0
├── README.md                     # Project overview, quickstart, principles
└── .gitignore                    # Ignores data/, checkpoints/, caches, plan/
```

Legend:  ✅ = implemented and tested,  🔲 = stub / not yet implemented.

---

## The five pipeline stages

Each stage reads from the previous stage's output directory. Every stage is
independently runnable via `make <stage>` or `python -m openandarax.<stage>.run`.

```
 ┌──────────┐    ┌───────────┐    ┌───────┐    ┌───────┐    ┌──────┐
 │   Data   │ →  │ Tokenizer │ →  │ Model │ →  │ Train │ →  │ Eval │
 └──────────┘    └───────────┘    └───────┘    └───────┘    └──────┘
   configs/        configs/        configs/      configs/     configs/
   data/v0.yaml    tokenizer/     model/        train/       eval/
                   v0.yaml        125m.yaml     v0-1gpu.yaml v0.yaml
```

### Stage 1 - Data (`src/openandarax/data/`)

**Input:** Raw internet sources (Wikipedia dump, Gutenberg archive).
**Output:** `data/processed/manifest.json` + compressed `.jsonl.zst` shards.

Internal pipeline:

```
 download → extract → clean → filter → dedup → shard → manifest
   │          │         │        │        │       │
   │          │         │        │        │       └─ pipeline/shard.py
   │          │         │        │        └─ pipeline/dedup.py
   │          │         │        └─ pipeline/filter.py
   │          │         └─ pipeline/clean.py
   │          └─ sources/wikipedia.py::extract()
   └─ sources/wikipedia.py::download()
```

Orchestrated by `data/run.py`, which:
1. Iterates over enabled sources in the config
2. Calls each source module's `download()` and `extract()`
3. Runs `clean → filter` per-source (preserves isolation)
4. Merges all filtered shards for cross-source `dedup`
5. Re-shards into final fixed-size shards with `shard.run()`
6. Writes `manifest.json` with SHA-256 per shard

**Key contract:** Every document in the pipeline is a JSON object with
exactly four fields: `text`, `source`, `license`, `id` - defined in
`data/schema.py`. No exceptions.

### Stage 2 - Tokenizer (`src/openandarax/tokenizer/`)

**Input:** `data/processed/` shards.
**Output:** `tokenizer/openandarax-v0/` (vocab + merges) + `data/tokenized/` (binary shards).

Not yet implemented. Will use HuggingFace `tokenizers` library to train a
byte-level BPE with 32K vocabulary, then encode the full corpus into
`uint16` binary shards for the training loop.

### Stage 3 - Model (`src/openandarax/model/`)

**Input:** Config only (architecture definition).
**Output:** A PyTorch `nn.Module`.

Not yet implemented. Pure PyTorch GPT-2-style transformer with RMSNorm,
RoPE, SwiGLU, and `F.scaled_dot_product_attention`. The `ModelConfig`
dataclass already exists in `model/transformer.py`.

### Stage 4 - Training (`src/openandarax/train/`)

**Input:** Model, tokenized shards, training config.
**Output:** `checkpoints/125m-v0/` (model weights + optimizer state).

Not yet implemented. Standard autoregressive training loop with bfloat16
mixed precision, gradient checkpointing, cosine LR schedule.

### Stage 5 - Evaluation (`src/openandarax/eval/`)

**Input:** Checkpoint, tokenizer, eval config.
**Output:** `eval/results/` (benchmark scores, perplexity).

Not yet implemented. Will use `lm-evaluation-harness` for standard
benchmarks (HellaSwag, ARC-Easy, PIQA, WinoGrande).

---

## Key files explained

### `src/openandarax/cli.py`
CLI entry point registered as the `openandarax` console command in
`pyproject.toml`. Subcommands: `data`, `tokenizer`, `train`, `eval`,
`verify`. Each subcommand lazy-imports its stage's `run()` function.
The `data` subcommand accepts `--config` and `--sample N` flags.

### `src/openandarax/utils.py`
Shared utilities used across all stages:
- `load_config(path)` - Parse a YAML config file.
- `sha256_file(path)` - Compute SHA-256 hex digest of a file.
- `write_manifest(path, entries)` - Write `manifest.json`.
- `read_manifest(path)` - Read `manifest.json`.
- `download_file(url, dest)` - HTTP download with progress bar and resume.

### `src/openandarax/verify.py`
Walks `data/processed/` and `data/tokenized/`, reads each `manifest.json`,
and verifies every shard's SHA-256 checksum matches. This is the last step
of `make all` - it guarantees bit-for-bit reproducibility.

### `src/openandarax/data/schema.py`
Defines `Document(text, source, license, id)` - the dataclass that every
document must conform to as it flows through the pipeline. Provides
`to_dict()` and `from_dict()` for JSON serialization. This is the contract
between source modules and pipeline stages.

### `src/openandarax/data/sources/wikipedia.py`
Handles Wikipedia English dump:
- `download(config, output_dir)` → downloads ~22 GB `.xml.bz2` dump.
- `extract(dump_path, output_dir, max_articles)` → streams XML with
  `iterparse`, strips MediaWiki markup via `mwparserfromhell`, writes
  `.jsonl.zst` shards of 50K documents each.
- Skips: redirects, disambiguation pages, non-article namespaces.
- Each document: `source="wikipedia"`, `license="CC-BY-SA-3.0"`,
  `id="wiki-en-{page_id}"`.

### `src/openandarax/data/pipeline/clean.py`
Source-agnostic text cleaning:
1. Unicode NFC normalization
2. HTML entity decoding
3. Control character removal (preserves `\n`, `\t`)
4. Whitespace collapse (runs of spaces → single space)
5. Blank line collapse (3+ newlines → 2)

`run(input_dir, output_dir)` processes all `.jsonl.zst` shards.

### `src/openandarax/data/pipeline/filter.py`
Heuristic quality filtering - no ML models, pure Python:
- Minimum document length (default 200 chars)
- Alphabetic character ratio (≥ 0.6)
- Mean word length (≥ 3.0 chars)
- Short line ratio (≤ 0.7 of lines under 30 chars)

`run(input_dir, output_dir, config)` processes shards, drops failing docs.

### `src/openandarax/data/pipeline/dedup.py`
Two-pass deduplication across all sources combined:
1. **Exact dedup** - SHA-256 of whitespace-normalized text. O(n).
2. **Near-dedup** - MinHash LSH via `datasketch`. 5-word shingles,
   128 permutations, 0.8 Jaccard threshold (configurable).

Loads all documents into memory (acceptable for v0 corpus size).

### `src/openandarax/data/pipeline/shard.py`
Final re-sharding after dedup:
- Splits documents into compressed `.jsonl.zst` shards of ~256 MB
  uncompressed (configurable via `shard_bytes`).
- Writes `manifest.json` with `{file, sha256, documents}` per shard.
- This manifest is the handoff artifact consumed by the tokenizer.

### `src/openandarax/data/run.py`
The pipeline orchestrator. Reads `configs/data/v0.yaml` and runs:
1. For each enabled source: `download()` → `extract()`
2. Per-source: `clean.run()` → `filter.run()`
3. Cross-source merge (symlinks) → `dedup.run()`
4. `shard.run()` → `manifest.json`

Supports `--sample N` flag to limit extraction to N documents per source
(for development and testing without downloading full dumps).

---

## Configuration system

All configs live under `configs/` and are plain YAML. Each stage's `run()`
function receives a config path, loads it with `utils.load_config()`, and
reads the keys it needs.

| File                      | Drives            | Key settings                                      |
|---------------------------|-------------------|---------------------------------------------------|
| `configs/data/v0.yaml`   | Data pipeline     | Sources, filter thresholds, dedup params, dirs     |
| `configs/tokenizer/v0.yaml` | Tokenizer      | Algorithm, vocab size (32K), special tokens, seed  |
| `configs/model/125m.yaml`| Model definition  | Layers (12), heads (12), dim (768), RoPE, SwiGLU   |
| `configs/train/v0-1gpu.yaml` | Training loop | Optimizer, LR schedule, batch size, precision      |
| `configs/eval/v0.yaml`   | Evaluation        | Benchmark list, perplexity settings                |

---

## Data flow (runtime artifacts)

These directories are created at runtime and are gitignored:

```
data/
├── raw/                    # Downloaded dumps (wikipedia/, gutenberg/)
│   └── wikipedia/
│       └── enwiki-latest-pages-articles.xml.bz2
├── extracted/              # JSONL shards per source (after XML parsing)
│   └── wikipedia/
│       ├── shard-000.jsonl.zst
│       ├── shard-001.jsonl.zst
│       └── ...
├── cleaned/                # After text cleaning
│   └── wikipedia/
│       └── shard-*.jsonl.zst
├── filtered/               # After quality filtering
│   ├── wikipedia/
│   │   └── shard-*.jsonl.zst
│   └── _merged/            # Symlinks to all filtered shards (for cross-source dedup)
├── deduped/                # After exact + near-dedup
│   └── shard-000.jsonl.zst
├── processed/              # ← Final data output
│   ├── manifest.json       # SHA-256 checksums + doc counts
│   ├── shard-000.jsonl.zst
│   ├── shard-001.jsonl.zst
│   └── ...
└── tokenized/              # Binary token shards (after tokenizer runs)
    ├── manifest.json
    └── shard-*.bin
```

Each `.jsonl.zst` file is a zstandard-compressed newline-delimited JSON file.
Every line is a document with exactly four fields:

```json
{"text": "...", "source": "wikipedia", "license": "CC-BY-SA-3.0", "id": "wiki-en-12345"}
```

---

## Dependencies

Defined in `pyproject.toml` under optional groups:

| Group  | Packages                                                    | Used by        |
|--------|-------------------------------------------------------------|----------------|
| core   | torch, numpy, pyyaml, zstandard, tqdm                       | All stages     |
| data   | mwparserfromhell, tokenizers, datasketch, requests, regex   | Data pipeline  |
| eval   | lm-eval                                                     | Evaluation     |
| dev    | pytest, ruff                                                | Development    |
| all    | Everything above                                            | `make dev`     |

---

## Testing

Tests are run with `pytest` and live under `tests/`, mirroring `src/`.

```
make test           # or: python -m pytest tests/ -v
make lint           # or: ruff check src/ tests/
```

Current state: **50 tests, all passing. 0 lint errors.**

Test strategy per module:
- **schema**: Dataclass roundtrip, missing fields, validation edge cases.
- **wikipedia**: Synthetic XML dump (no network), extraction, skip logic, markup stripping.
- **clean/filter/dedup**: Unit tests for each rule or heuristic.
- **shard**: Shard splitting, manifest checksums, empty/multi-input cases.
- **run (pipeline)**: End-to-end with mocked download/extract - verifies
  the full chain produces the correct document count after filtering + dedup.

---

## Conventions

- **License headers:** Every `.py` file starts with a 4-line SPDX header
  (Linux kernel convention):
  ```python
  # SPDX-License-Identifier: Apache-2.0
  # Copyright (c) 2026 OpenAndarax Contributors
  # This file is part of OpenAndarax - https://github.com/openandarax/openandarax
  # ---------------------------------------------------------------------------
  ```
- **Import sorting:** Enforced by `ruff` (isort rules). stdlib → third-party → local.
- **Line length:** 100 characters (`pyproject.toml` → `[tool.ruff]`).
- **Python version:** 3.11+ (uses `X | Y` union types, `match` not used yet).
- **Logging:** Each module creates `log = logging.getLogger("openandarax.<module>")`.
- **File endings:** Every Python file ends with a comment block:
  ```python
  # ---------------------------------------------------------------------------
  # End of <filename>.py
  # ---------------------------------------------------------------------------
  ```

---

## Build commands

| Command          | What it does                                      |
|------------------|---------------------------------------------------|
| `make all`       | Full pipeline: data → tokenizer → train → eval → verify |
| `make data`      | Download sources, extract, clean, filter, dedup, shard |
| `make tokenizer` | Train BPE tokenizer + encode corpus               |
| `make train`     | Train the model                                    |
| `make eval`      | Run evaluation benchmarks                          |
| `make verify`    | Check SHA-256 of all artifacts against manifests   |
| `make dev`       | Install project in editable mode with all deps     |
| `make test`      | Run pytest                                         |
| `make lint`      | Run ruff linter                                    |
| `make format`    | Auto-format with ruff                              |
| `make clean`     | Remove all runtime artifacts (data, checkpoints)   |

---

## Implementation status

| Component             | Status     | Files                          | Tests |
|-----------------------|------------|--------------------------------|-------|
| Project scaffold      | ✅ Done    | pyproject.toml, Makefile, etc. | -     |
| Document schema       | ✅ Done    | data/schema.py                 | 6     |
| Wikipedia source      | ✅ Done    | data/sources/wikipedia.py      | 10    |
| Text cleaning         | ✅ Done    | data/pipeline/clean.py         | 7     |
| Quality filtering     | ✅ Done    | data/pipeline/filter.py        | 7     |
| Deduplication         | ✅ Done    | data/pipeline/dedup.py         | 5     |
| Sharding + manifest   | ✅ Done    | data/pipeline/shard.py         | 5     |
| Pipeline orchestrator | ✅ Done    | data/run.py                    | 3     |
| CLI + --sample flag   | ✅ Done    | cli.py                         | -     |
| Gutenberg source      | 🔲 Stub   | data/sources/gutenberg.py      | 0     |
| Data quality checks   | 🔲 Stub   | data/checks/                   | 0     |
| Tokenizer             | 🔲 Stub   | tokenizer/run.py               | 1     |
| Model (transformer)   | 🔲 Stub   | model/transformer.py           | 1     |
| Training loop         | 🔲 Stub   | train/run.py                   | 1     |
| Evaluation            | 🔲 Stub   | eval/run.py                    | 1     |
| Verify                | ✅ Done    | verify.py                      | 2     |

**Total: 1,450 lines source / 806 lines tests / 50 tests passing.**

---

## What's next

The planned implementation order (see `docs/plan/phase2.md` for details):

1. **Step 3 - Gutenberg source** → `data/sources/gutenberg.py`
2. **Step 4 - Tokenizer** → BPE training + corpus encoding
3. **Step 5 - Model + Training** → Transformer implementation + training loop
4. **Step 6 - Eval + Release** → Benchmarks, cards, tag `v0.0.1`

---

## Adding a new data source

To add a source (e.g., `arxiv`), create a module at
`src/openandarax/data/sources/arxiv.py` with two functions:

```python
def download(config: dict, output_dir: Path) -> Path:
    """Download the raw data. Return path to the downloaded file."""
    ...

def extract(dump_path: Path, output_dir: Path, max_articles: int = 0) -> list[Path]:
    """Extract documents into .jsonl.zst shards. Return list of shard paths."""
    ...
```

Each extracted document must follow the schema:
```json
{"text": "...", "source": "arxiv", "license": "...", "id": "arxiv-2301.00001"}
```

Then register the module in `data/run.py`'s `SOURCE_MODULES` dict and add
a config block in `configs/data/v0.yaml`.

The pipeline stages (clean, filter, dedup, shard) are source-agnostic and
will process the new source automatically.
