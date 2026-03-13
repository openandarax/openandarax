# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""
Training: training loop, optimizer, checkpointing.

INPUT:  data/tokenized/shard-{NNN}.bin  — token shards
        configs/model/*.yaml            — model config
        configs/train/*.yaml            — training hyperparameters
OUTPUT: checkpoints/{run_name}/step-{N}/ — model + optimizer state
        checkpoints/{run_name}/training_log.jsonl — per-step metrics
"""
# ---------------------------------------------------------------------------
# End of __init__.py
# ---------------------------------------------------------------------------
