# Reproducible build environment for OpenAndarax
# Usage:
#   podman build -t openandarax .
#   podman run --gpus all -v ./data:/workspace/data openandarax make all

FROM python:3.11-slim

WORKDIR /workspace

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY pyproject.toml README.md LICENSE Makefile ./
COPY src/ src/
COPY configs/ configs/

# Install project with all dependencies
RUN pip install --no-cache-dir -e ".[all]"

# Default: run the full pipeline
CMD ["make", "all"]
