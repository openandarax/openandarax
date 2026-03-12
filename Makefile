.PHONY: all data tokenizer train eval verify clean dev test lint

PYTHON ?= python

# -- Full pipeline --
all: data tokenizer train eval verify

# -- Individual stages --
data:
	$(PYTHON) -m openandarax.data.run --config configs/data/v0.yaml

tokenizer:
	$(PYTHON) -m openandarax.tokenizer.run --config configs/tokenizer/v0.yaml

train:
	$(PYTHON) -m openandarax.train.run --config configs/train/v0-1gpu.yaml

eval:
	$(PYTHON) -m openandarax.eval.run --config configs/eval/v0.yaml

verify:
	$(PYTHON) -m openandarax.verify

# -- Development --
dev:
	pip install -e ".[all]"

test:
	$(PYTHON) -m pytest tests/ -v

lint:
	$(PYTHON) -m ruff check src/ tests/

format:
	$(PYTHON) -m ruff format src/ tests/

clean:
	rm -rf data/raw data/extracted data/cleaned data/filtered data/deduped data/processed data/tokenized
	rm -rf checkpoints eval/results
	rm -rf build dist *.egg-info
