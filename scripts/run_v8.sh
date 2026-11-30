#!/usr/bin/env bash
# v8 (docs/PREREG_v8.md): router test on new data. Needs start_servers.sh already up (27B :18030 + System 1 :18031).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
python scripts/perception_v8.py
echo ALL-DONE
