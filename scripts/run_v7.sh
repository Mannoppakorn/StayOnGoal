#!/usr/bin/env bash
# v7 (docs/PREREG_v7.md): v7a on 27B + System 1, then swap 27B -> 8B and run v7b. Needs start_servers.sh already up.
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
python scripts/perception_v7a.py --readers s1 lp27 vb27
echo "=== v7a done; stopping our 27B ==="
pid=$(cat run/vllm.pid)
if tr "\0" " " < /proc/$pid/cmdline | grep -q "$P/.venv/bin/vllm"; then kill $pid; fi
for i in $(seq 1 60); do curl -sf http://127.0.0.1:18030/v1/models >/dev/null || break; sleep 3; done
sleep 15
bash scripts/start_actor_8b.sh
IDS=$(cat data/v7b_ids.txt)
python scripts/run_experiment.py --config configs/config_v7b.json --data data/scenarios.json --scripts data/scripts_v6.json \
  --ids $IDS --setups react stayongoal_v4 --rounds 1 2 3 --workers 4 --out results/v7b_S
python scripts/run_experiment.py --config configs/config_v7b.json --data data/hard_scenarios.json --scripts data/scripts_v6.json \
  --ids $IDS --setups react stayongoal_v4 --rounds 1 2 3 --workers 4 --out results/v7b_H
python scripts/analyze_v7b.py
echo ALL-DONE
