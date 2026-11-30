#!/usr/bin/env bash
# Phase 1: environment + models (run once on the A100 machine)
# A100 shared-server version: no system-wide install; uses the existing $P/ollama-bin/bin/ollama
# as our own process on 127.0.0.1:18031 with models in $P/ollama-models.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh

[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
python -c "import vllm" 2>/dev/null || pip install -U vllm
python -c "import huggingface_hub" 2>/dev/null || pip install -U "huggingface_hub[cli]"
python -c "import vllm; print('vllm', vllm.__version__)"

$P/ollama-bin/bin/ollama --version || true
start_our_ollama
$P/ollama-bin/bin/ollama pull "$S1_MODEL"

if command -v hf >/dev/null; then hf download "$S2_MODEL"; else huggingface-cli download "$S2_MODEL"; fi
nvidia-smi --query-gpu=memory.used,memory.total --format=csv
echo "setup done"
echo ALL-DONE
