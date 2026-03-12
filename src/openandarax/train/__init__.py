"""
Training: training loop, optimizer, checkpointing.

INPUT:  data/tokenized/shard-{NNN}.bin  — token shards
        configs/model/*.yaml            — model config
        configs/train/*.yaml            — training hyperparameters
OUTPUT: checkpoints/{run_name}/step-{N}/ — model + optimizer state
        checkpoints/{run_name}/training_log.jsonl — per-step metrics
"""
