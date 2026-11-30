#!/usr/bin/env bash
# v9b addendum (docs/PREREG_v9.md): b-all, started only after run_v9b.sh has finished (same load as the other bots).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
until grep -q ALL-DONE logs/v9b.log; do sleep 30; done
python scripts/run_v9.py --ball --workers 4
echo ALL-DONE
