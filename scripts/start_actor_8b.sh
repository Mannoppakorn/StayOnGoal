#!/usr/bin/env bash
# v3 stage 2: second vLLM instance for the small actor (Qwen/Qwen3-8B, bf16) on 127.0.0.1:18032, pidfile run/vllm8b.pid
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
export GPU_UTIL8="${GPU_UTIL8:-0.28}"
V=http://127.0.0.1:18032
if ! curl -sf $V/v1/models >/dev/null; then
  setsid nohup bash -c 'echo $$ > "$P/run/vllm8b.pid"; exec "$P/.venv/bin/vllm" serve Qwen/Qwen3-8B --served-model-name qwen3-8b \
    --host 127.0.0.1 --port 18032 --max-model-len 16384 --gpu-memory-utilization $GPU_UTIL8 --dtype bfloat16 --max-num-seqs 32' \
    > logs/vllm8b.log 2>&1 < /dev/null &
fi
for i in $(seq 1 180); do curl -sf $V/v1/models >/dev/null && break; sleep 5; done
curl -s $V/v1/models | head -c 200; echo
