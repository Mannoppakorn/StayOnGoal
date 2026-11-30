#!/usr/bin/env bash
# v9d (docs/PREREG_v9.md, v9d section): note + all messages every turn (aturn, cturn).
# Needs: start_servers.sh already up (27B bf16 :18030 + System 1 :18031).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
python scripts/run_v9.py --v9d --workers 4
echo ALL-DONE
