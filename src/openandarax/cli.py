# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 OpenAndarax Contributors
# This file is part of OpenAndarax — https://github.com/openandarax/openandarax
# ---------------------------------------------------------------------------
"""Command-line interface for OpenAndarax."""

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="openandarax",
        description="OpenAndarax: A fully open, reproducible language model distribution.",
    )
    subparsers = parser.add_subparsers(dest="command")

    # Each stage registers its subcommand
    sub_data = subparsers.add_parser("data", help="Run the data pipeline")
    sub_data.add_argument("--config", required=True, help="Path to data config YAML")
    sub_data.add_argument(
        "--sample", type=int, default=0,
        help="Limit each source to N documents (for testing)",
    )

    sub_tok = subparsers.add_parser("tokenizer", help="Train or apply the tokenizer")
    sub_tok.add_argument("--config", required=True, help="Path to tokenizer config YAML")

    sub_train = subparsers.add_parser("train", help="Train the model")
    sub_train.add_argument("--config", required=True, help="Path to training config YAML")

    sub_eval = subparsers.add_parser("eval", help="Evaluate a checkpoint")
    sub_eval.add_argument("--config", required=True, help="Path to eval config YAML")

    subparsers.add_parser("verify", help="Verify artifact checksums")

    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 1

    if args.command == "data":
        from openandarax.data.run import run
        return run(args.config, sample=args.sample)
    elif args.command == "tokenizer":
        from openandarax.tokenizer.run import run
        return run(args.config)
    elif args.command == "train":
        from openandarax.train.run import run
        return run(args.config)
    elif args.command == "eval":
        from openandarax.eval.run import run
        return run(args.config)
    elif args.command == "verify":
        from openandarax.verify import run
        return run()

    return 0


if __name__ == "__main__":
    sys.exit(main())
# ---------------------------------------------------------------------------
# End of cli.py
# ---------------------------------------------------------------------------
