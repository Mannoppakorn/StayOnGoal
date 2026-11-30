#!/usr/bin/env bash
# v9f (docs/PREREG_v9.md, v9f section): c-turn3 NOISY then SHARDED, then the rest of v9e SHARDED (bturn, cturn2).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
python scripts/run_v9.py --v9f --workers 4
python scripts/run_v9.py --v9e --workers 4
echo ALL-DONE
