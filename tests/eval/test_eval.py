# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Smoke tests for evaluation config."""


def test_eval_config_loads():
    """Eval config is valid YAML and has expected keys."""
    from openandarax.utils import load_config

    config = load_config("configs/eval/v0.yaml")
    assert "tasks" in config
    assert len(config["tasks"]) > 0
# ---------------------------------------------------------------------------
# End of test_eval.py
# ---------------------------------------------------------------------------
