#!/usr/bin/env bash
# v6 (docs/PREREG_v6.md): S + H x 3 setups x 3 wordings with fixed customer scripts, then MASSIVE en-US (System 1 + 27B).
# Needs: start_servers.sh already running (27B bf16 + System 1) and data/scripts_v6.json.
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
SET="react react_check stayongoal_v4"
python scripts/run_experiment.py --data data/scenarios.json --scripts data/scripts_v6.json \
  --setups $SET --rounds 1 2 3 --workers 4 --out results/v6_S
python scripts/run_experiment.py --data data/hard_scenarios.json --scripts data/scripts_v6.json \
  --setups $SET --rounds 1 2 3 --workers 4 --out results/v6_H
python scripts/analyze_v6.py
python scripts/perception_massive.py --locale en-US --arms s1 b27
echo ALL-DONE
