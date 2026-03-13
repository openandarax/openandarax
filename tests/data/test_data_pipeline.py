# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Smoke tests for the data pipeline."""


def test_data_config_loads():
    """Config file is valid YAML and has expected keys."""
    from openandarax.utils import load_config

    config = load_config("configs/data/v0.yaml")
    assert "sources" in config
    assert "pipeline" in config
    assert "output" in config


def test_jsonl_schema():
    """Verify that a sample JSONL document has the required fields."""
    required_fields = {"text", "source", "license", "id"}
    sample = {"text": "Hello world.", "source": "test", "license": "CC0", "id": "test-001"}
    assert required_fields.issubset(sample.keys())
# ---------------------------------------------------------------------------
# End of test_data_pipeline.py
# ---------------------------------------------------------------------------
