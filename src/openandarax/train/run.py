# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Training loop entry point."""

import sys

from openandarax.utils import load_config


def run(config_path: str) -> int:
    """Run model training."""
    _config = load_config(config_path)  # noqa: F841
    print(f"Running training with config: {config_path}")
    # TODO: Implement training loop
    print("Training not yet implemented.")
    return 0


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    sys.exit(run(args.config))
# ---------------------------------------------------------------------------
# End of run.py
# ---------------------------------------------------------------------------
