#!/usr/bin/env bash
# Phase 4: full experiment in the background. Safe to close the terminal.
#   bash scripts/run_all.sh                 -> round 1 only (pilot), 4 workers
#   ROUNDS="2 3" bash scripts/run_all.sh    -> later rounds
#   tail -f logs/experiment.log        -> progress
# A100 shared-server version: setsid nohup + pidfile (run/run_all.pid) instead of tmux; ALL-DONE at the end.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
mkdir -p logs
CMD="source scripts/a100_env.sh && source .venv/bin/activate && python scripts/run_experiment.py --rounds ${ROUNDS:-1} --workers ${WORKERS:-4} 2>&1 | tee -a logs/experiment.log && python scripts/analyze.py 2>&1 | tee logs/analyze.log && bash scripts/package_results.sh; echo ALL-DONE | tee -a logs/experiment.log"
export CMD
setsid nohup bash -c 'echo $$ > "$P/run/run_all.pid"; exec bash -c "$CMD"' > logs/run_all.nohup 2>&1 < /dev/null &
sleep 1; echo "started with setsid nohup (pid $(cat run/run_all.pid))"
