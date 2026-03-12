"""Smoke tests for training config."""


def test_train_config_loads():
    """Training config is valid YAML and has expected keys."""
    from openandarax.utils import load_config

    config = load_config("configs/train/v0-1gpu.yaml")
    assert "optimizer" in config
    assert "scheduler" in config
    assert config["micro_batch_size"] == 8
