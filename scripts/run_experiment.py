"""Runs the main experiment: scenarios x setups x rounds. Resumable: finished runs are skipped.

Examples
  python scripts/run_experiment.py --mock --limit 3                # pipeline check, no models
  python scripts/run_experiment.py --limit 2 --rounds 1            # Phase 2 smoke test (real models)
  python scripts/run_experiment.py --rounds 1 2 3 --workers 4      # Phase 4 full run (round by round)

Logs: results/runs/<setup>/<scenario>_r<round>.json   (one JSON per conversation)
Rounds run in order (all of round 1 first), so partial results are usable for the presentation.
Within a round the (scenario, setup) jobs are shuffled with a fixed seed so all setups see the same
server load on average (fair timing).
"""
import argparse
import json
import os
import random
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from stayongoal.agents import SETUPS  # noqa: E402
from stayongoal.runner import ROOT, load_config, make_clients, run_episode  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, nargs="+", default=[1])
    ap.add_argument("--setups", nargs="+", default=SETUPS, choices=SETUPS)
    ap.add_argument("--limit", type=int, default=None, help="first N scenarios only")
    ap.add_argument("--ids", nargs="+", default=None, help="only these scenario ids, e.g. S14 S41")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--mock", action="store_true", help="no models: rule-based stand-ins")
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "runs"))
    ap.add_argument("--config", default=None)
    ap.add_argument("--data", default=os.path.join(ROOT, "data", "scenarios.json"), help="scenario file")
    ap.add_argument("--collect", action="store_true", help="dev only: log System 2 shadow answers (v2 calibration)")
    ap.add_argument("--scripts", default=None,
                    help="v6: fixed customer scripts (data/scripts_v6.json); round r uses variant r")
    a = ap.parse_args()

    cfg, th = load_config(a.config)
    if a.collect:
        cfg["v2_collect"] = True
    with open(a.data, encoding="utf-8") as f:
        scenarios = json.load(f)
    if a.ids:
        scenarios = [s for s in scenarios if s["id"] in set(a.ids)]
    if a.limit:
        scenarios = scenarios[: a.limit]
    if a.mock:
        a.out = os.path.join(ROOT, "results", "mock_runs")
    scripts = None
    if a.scripts:
        with open(a.scripts, encoding="utf-8") as f:
            scripts = json.load(f)
        scenarios = [s for s in scenarios if s["id"] in scripts]
    clients = make_clients(cfg, mock=a.mock)
    print(f"thresholds: {th}")
    print(f"{len(scenarios)} scenarios x {len(a.setups)} setups x rounds {a.rounds}")

    for rnd in a.rounds:
        rs = scenarios
        if scripts is not None:  # round r = script variant r (same text for every setup)
            rs = [dict(s, script=scripts[s["id"]]["variants"][rnd - 1]["turns"], script_variant=rnd) for s in scenarios]
        jobs = [(s, setup) for s in rs for setup in a.setups]
        random.Random(rnd).shuffle(jobs)
        todo = []
        for s, setup in jobs:
            path = os.path.join(a.out, setup, f"{s['id']}_r{rnd}.json")
            if not os.path.exists(path):
                todo.append((s, setup, path))
        print(f"\n=== round {rnd}: {len(todo)} to run ({len(jobs) - len(todo)} already done) ===", flush=True)
        t0, done, fails = time.time(), 0, 0

        def work(job):
            s, setup, path = job
            log = run_episode(s, setup, rnd, clients, cfg, th)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(log, f, ensure_ascii=False, indent=1)
            return s["id"], setup, log["end_reason"], log["agent_time_s"]

        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            futs = [ex.submit(work, j) for j in todo]
            for fut in as_completed(futs):
                try:
                    sid, setup, why, t = fut.result()
                    done += 1
                    print(f"[r{rnd} {done}/{len(todo)} {time.time() - t0:6.0f}s] {sid} {setup:12s} "
                          f"{why:15s} agent {t:6.1f}s", flush=True)
                except Exception:
                    fails += 1
                    traceback.print_exc()
        print(f"round {rnd} finished: {done} ok, {fails} failed, {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
