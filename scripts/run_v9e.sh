#!/usr/bin/env bash
# v9e (docs/PREREG_v9.md, v9e section): note focuses the 27B every turn (bturn, cturn2).
# Needs: start_servers.sh already up (27B bf16 :18030 + System 1 :18031).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
python scripts/run_v9.py --v9e --workers 4
echo ALL-DONE
