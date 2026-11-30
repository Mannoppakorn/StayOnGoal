#!/usr/bin/env bash
# v9 (docs/PREREG_v9.md): write SHARDED scripts with the 27B, then run a/b/c/c+ on CONCAT/SHARDED/NOISY.
# Needs: start_servers.sh already up (27B bf16 :18030 + System 1 :18031).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
source .venv/bin/activate
python scripts/make_shards_v9.py
python scripts/run_v9.py --workers 4
echo ALL-DONE
