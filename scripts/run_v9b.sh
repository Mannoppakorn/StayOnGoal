#!/usr/bin/env bash
# v9b (docs/PREREG_v9.md, v9b section): c-all / c-filter / a-end on the same SHARDED + NOISY scripts as v9.
# Needs: start_servers.sh already up (27B bf16 :18030 + System 1 :18031) and data/shards_v9.json from v9.
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
python scripts/run_v9.py --v9b --workers 4
echo ALL-DONE
