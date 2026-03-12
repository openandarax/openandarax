"""
Model: transformer architecture definition.

INPUT:  A YAML config specifying layers, heads, hidden dim, etc.
OUTPUT: A PyTorch nn.Module that can be instantiated from config.

The model is implemented in pure PyTorch (~300 lines) for full auditability.
No HuggingFace transformers dependency — the architecture is the source code.
"""
