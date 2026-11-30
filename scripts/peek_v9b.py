"""Read-only peek at finished v9b runs: success + median 27B tokens per bot, on the stories finished so far,
next to a / b from v9 on the SAME stories. Writes nothing.  python scripts/peek_v9b.py"""
import glob
import json
import os
import statistics as st
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from stayongoal.metrics import score  # noqa: E402

R = os.path.join(ROOT, "results", "v9", "runs")
for cond in ("sharded", "noisy"):
    got = {}
    for s in ("call", "cfilt", "aend", "ball", "a", "b", "c"):
        got[s] = {os.path.basename(f)[:-5]: score(json.load(open(f, encoding="utf-8")))
                  for f in glob.glob(os.path.join(R, cond, s, "*.json"))}
    for s in ("call", "cfilt", "aend", "ball"):
        ks = sorted(got[s])
        if not ks:
            continue
        line = [f"{cond:7s} {s:5s} n={len(ks):2d}  ok={sum(got[s][k]['success'] for k in ks):2d}  tok={st.median(got[s][k]['s2_tokens'] for k in ks):6.0f}"]
        for ref in ("a", "b", "c"):
            rk = [k for k in ks if k in got[ref]]
            line.append(f"| {ref}(v9) ok={sum(got[ref][k]['success'] for k in rk):2d} tok={st.median(got[ref][k]['s2_tokens'] for k in rk):6.0f}")
        print(" ".join(line))
