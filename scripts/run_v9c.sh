#!/usr/bin/env bash
# v9c (docs/PREREG_v9.md, v9c section): who decides WHEN to act. Starts after b-all has finished (same load).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
until grep -q ALL-DONE logs/v9b_ball.log; do sleep 30; done
python scripts/run_v9.py --v9c --workers 4
echo ALL-DONE
