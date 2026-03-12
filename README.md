# OpenAndarax

A fully open, reproducible language model distribution.

OpenAndarax is an open source project that publishes the complete stack required to build a language model from scratch: training data, data pipeline, tokenizer, model architecture, training code, checkpoints, and evaluation results. Every component is publicly auditable, reproducible, and licensed for both commercial and non-commercial use.

The goal is not to produce a frontier model. The goal is to produce a model that anyone can **rebuild from source**, verify, fork, and redistribute with full legal clarity — the same principles that made Linux possible.

## Project Status

**Phase 0** — Building the v0 end-to-end pipeline. Not yet ready for contributions.

## What This Project Provides

**A reproducible training corpus.** A curated English-language dataset built entirely from redistributable sources (CC0, Public Domain, CC BY, CC BY-SA). Every document has clear provenance. The full pipeline — download, extraction, cleaning, filtering, deduplication — is published as source code. Shard checksums and manifests are provided so anyone can verify they have the same data.

**A training pipeline.** Model architecture, tokenizer, and training loop implemented in PyTorch with no opaque dependencies. All training hyperparameters are published as versioned configuration files. Training logs and intermediate checkpoints are released alongside final weights.

**An evaluation suite.** Standardized benchmark results for every release, with documented methodology and reproducible evaluation scripts. Regression thresholds prevent silent quality degradation between versions.

**An open contribution model.** Structured paths for contributing data sources, pipeline improvements, architecture changes, and evaluation tasks. Automated CI checks enforce licensing, formatting, privacy, and quality constraints on every contribution.

## Architecture

The project is organized as a sequence of pipeline stages. Each stage reads a defined input format and writes a defined output format, so work on any stage is self-contained — you only need to understand the data you consume and the data you produce.

```
Data Pipeline ──▶ Tokenizer ──▶ Training ──▶ Evaluation
   (JSONL)        (shards)    (checkpoints)   (reports)
```

| Stage | Purpose | Interface |
|-------|---------|-----------|
| Data | Download, clean, filter, and deduplicate training text | Produces compressed JSONL with per-shard manifests and checksums |
| Tokenizer | Train a BPE tokenizer on the processed corpus | Consumes JSONL, produces token shard binaries |
| Model | Define the transformer architecture | Pure PyTorch module, loadable from config |
| Training | Train the model on tokenized data | Consumes token shards, produces checkpoints and logs |
| Evaluation | Benchmark model quality | Consumes checkpoints, produces scored reports |

## Current Release Target: v0

| Component | Specification |
|-----------|---------------|
| Language | English |
| Dataset sources | Wikipedia (CC BY-SA 3.0), Project Gutenberg (Public Domain) |
| Corpus size | ~10-15 GB clean text, ~3-4B tokens |
| Tokenizer | Byte-level BPE, 32K vocabulary |
| Model | 125M parameters, 12-layer transformer with RoPE and SwiGLU |
| Training hardware | Single consumer GPU (reference: NVIDIA RTX 3060 6 GB) |
| License | Apache 2.0 (code), CC BY-SA 3.0 (dataset, due to Wikipedia) |

## Quickstart

Requirements: Python 3.11+, PyTorch 2.x, ~60 GB disk space (for raw + processed data).

```
git clone https://github.com/openandarax/openandarax.git
cd openandarax
pip install -e .
```

Build everything from source:

```
make data        # Download and process the training corpus
make tokenizer   # Train the tokenizer
make train       # Train the model
make eval        # Run the evaluation suite
make verify      # Verify all artifact checksums
```

Or run the full pipeline:

```
make all
```

## Repository Structure

```
openandarax/
├── src/openandarax/
│   ├── data/           Data pipeline: download, clean, filter, deduplicate
│   ├── tokenizer/      Tokenizer training and encoding
│   ├── model/          Model architecture definition
│   ├── train/          Training loop and checkpointing
│   └── eval/           Evaluation harness and reporting
├── configs/            Versioned YAML configurations for all modules
├── tests/              Per-module tests
├── docs/               Data cards, model cards, and contributor guides
├── Makefile            Top-level build commands
├── pyproject.toml      Python packaging and dependencies
└── Containerfile       Reproducible build environment
```

## Versioning

OpenAndarax versions its components independently to avoid silent breaking changes:

| Component | Version scheme | Example |
|-----------|---------------|---------|
| Dataset | `data-vX.Y` | `data-v0.1` |
| Tokenizer | `tok-vX` | `tok-v0` |
| Model weights | `model-{size}-vX.Y` | `model-125m-v0.1` |
| Training recipe | `recipe-vX.Y` | `recipe-v0.1` |

A **release** is a named combination of these versions with full evaluation results.

## Principles

**Auditability over convenience.** Every artifact — data, code, weights — can be inspected and understood. We prefer readable implementations over abstraction layers.

**Reproducibility over performance.** The reference pipeline prioritizes determinism and clarity. Optimized implementations are welcome as alternatives, not replacements.

**Legal clarity over scale.** The core dataset only includes sources with redistribution-friendly licenses. We maintain a strict allowlist. Sources that cannot be redistributed are supported through "recipe-only" modules that publish processing scripts without hosting the text.

**Incremental correctness.** Each release must pass automated checks for licensing compliance, data integrity (checksums), training stability (loss curves), and evaluation quality (regression thresholds). No release ships without a complete evaluation report.

## Contributing

OpenAndarax is in its earliest stages of development. We are not yet accepting contributions, but we welcome your interest. If you would like to follow the project's progress or discuss its direction, watch this repository or open a discussion thread.

Contribution guidelines — including data submission workflows, CI checks, and the review process — will be published once the v0 pipeline is functional.

## License

All code in this repository is licensed under the [Apache License 2.0](LICENSE).

Dataset licensing varies by source and is documented in per-source metadata files and the project [Data Card](docs/DATA_CARD.md).

## Links

- Repository: [github.com/openandarax/openandarax](https://github.com/openandarax/openandarax)
- Model releases: [huggingface.co/openandarax](https://huggingface.co/openandarax)
