#!/usr/bin/env bash
# System 1 via the authors' own server (openthai_systemone.server, same /v1/systemone JSON contract as Ollama).
# Used because Ollama 0.40.16 -> "not a llama.cpp decision model" and 0.35.1 -> "does not support decision".
# Separate venv (.venv-s1: torch 2.15 + transformers 5.23, package pinned to commit 5d04bcc), 127.0.0.1:18031.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
if [ -f run/system1.pid ] && grep -qa "$P/.venv-s1" /proc/$(cat run/system1.pid)/cmdline 2>/dev/null \
   && curl -sf http://$OLLAMA_HOST/healthz >/dev/null; then echo "system1 already up"; exit 0; fi
export OPENTHAI_SYSTEMONE_MODEL=iapp/OpenThai-SystemOne
setsid nohup bash -c 'echo $$ > "$P/run/system1.pid"; exec nice -n 10 "$P/.venv-s1/bin/uvicorn" openthai_systemone.server:app \
  --host 127.0.0.1 --port $OLLAMA_PORT_OURS' > logs/system1.log 2>&1 < /dev/null &
for i in $(seq 1 60); do curl -sf http://$OLLAMA_HOST/healthz >/dev/null && break; sleep 2; done
curl -s -m 180 -H 'Content-Type: application/json' http://$OLLAMA_HOST/v1/systemone -d '{"model":"iapp/openthai-systemone:0.8b","state":{"msg":"ขอยกเลิกออเดอร์ค่ะ"},"questions":{"refund":{"type":"noul","instructions":"ลูกค้าขอยกเลิกหรือไม่"},"intent":{"type":"choice","instructions":"ลูกค้าต้องการอะไร","criteria":{"cancel":"ยกเลิก","track":"ติดตามพัสดุ"}}}}'; echo
