# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Smoke tests for model architecture."""


def test_model_config_loads():
    """Model config is valid YAML and has expected keys."""
    from openandarax.utils import load_config

    config = load_config("configs/model/125m.yaml")
    assert config["vocab_size"] == 32768
    assert config["n_layers"] == 12
    assert config["d_model"] == 768
# ---------------------------------------------------------------------------
# End of test_model.py
# ---------------------------------------------------------------------------
