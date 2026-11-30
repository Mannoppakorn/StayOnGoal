#!/usr/bin/env bash
# Starts System 1 (authors' openthai_systemone server, see start_system1.sh) and System 2 + customer simulator (vLLM, OpenAI-compatible).
# A100 shared-server version: vLLM on 127.0.0.1:18030 (FP8, 0.45 of the GPU), Ollama on 127.0.0.1:18031.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
bash scripts/start_system1.sh
V=http://127.0.0.1:$VLLM_PORT_OURS
if ! curl -sf $V/v1/models >/dev/null; then
  # round 1 (pilot): PRECISION=fp8 GPU_UTIL=0.45 · v2 runs: PRECISION=bf16 GPU_UTIL=0.82
  export GPU_UTIL="${GPU_UTIL:-0.45}" PRECISION="${PRECISION:-fp8}"
  export QFLAG=""; [ "$PRECISION" = "fp8" ] && QFLAG="--quantization fp8"
  echo "vLLM precision=$PRECISION gpu_util=$GPU_UTIL" | tee logs/vllm_precision.txt
  setsid nohup bash -c 'echo $$ > "$P/run/vllm.pid"; exec "$P/.venv/bin/vllm" serve "$S2_MODEL" --served-model-name openthai2 \
    --host 127.0.0.1 --port $VLLM_PORT_OURS --max-model-len 16384 --gpu-memory-utilization $GPU_UTIL \
    --dtype bfloat16 $QFLAG --max-num-seqs 32' > logs/vllm.log 2>&1 < /dev/null &
fi
echo -n "waiting for vLLM"
for i in $(seq 1 180); do curl -sf $V/v1/models >/dev/null && break; echo -n "."; sleep 5; done
echo
curl -s $V/v1/models | head -c 300; echo
# System 1 smoke call is done in start_system1.sh
: curl -s http://$OLLAMA_HOST/v1/systemone -d '{"model":"iapp/openthai-systemone:0.8b","state":{"msg":"ขอยกเลิกออเดอร์ค่ะ"},"questions":{"refund":{"type":"noul","instructions":"ลูกค้าขอยกเลิกหรือไม่"}}}' | head -c 400; echo
