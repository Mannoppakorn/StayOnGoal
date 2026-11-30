#!/usr/bin/env bash
# Phase 5: bundle everything needed for the paper/slides into results.zip
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] && source .venv/bin/activate
python scripts/analyze.py > logs/analyze.log 2>&1 || true
nvidia-smi > results/gpu_info.txt 2>&1 || true
pip freeze > results/pip_freeze.txt 2>/dev/null || true
cp configs/*.json results/ 2>/dev/null || true
rm -f results.zip
python - <<'PY'
import os, zipfile
with zipfile.ZipFile("results.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for root in ["results", "logs"]:
        for d, _, fs in os.walk(root):
            if "mock" in d:
                continue
            for f in fs:
                z.write(os.path.join(d, f))
print("results.zip", os.path.getsize("results.zip") // 1024, "KB")
PY
