"""Score v7b (docs/PREREG_v7.md): 8B actor, (a) react vs (c) stayongoal_v4, change-of-mind stories x 3 wordings.
Writes results/v7b_summary.md and results/v7b_demo_cases.json (stories where the two bots differ the SAME way in all 3 wordings)."""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from analyze_v6 import cluster_ci, mcnemar, mean  # noqa: E402
from stayongoal.metrics import score  # noqa: E402

A, C = "react", "stayongoal_v4"


def load(prefix):
    R = {}
    for part in ("S", "H"):
        for s in (A, C):
            for fp in glob.glob(os.path.join(ROOT, "results", f"{prefix}_{part}", s, "*_r[123].json")):
                L = json.load(open(fp, encoding="utf-8"))
                if not L["gold"]["goal_change"]:
                    continue
                m = score(L)
                s2 = [c for c in L["agent_calls"] if c["who"] == "system2"]
                R.setdefault(s, {})[(L["scenario_id"], L["round"])] = {
                    "success": m["success"], "offgoal": m["off_goal_actions"], "hand_done": bool(L["transferred"]),
                    "hand_exp": bool(L["gold"]["expect_handoff"]), "tok": sum(c["prompt_tokens"] + c["completion_tokens"] for c in s2),
                    "time": L["agent_time_s"], "err": L["end_reason"] == "agent_error"}
    return R


def main():
    R = load("v7b")
    keys = sorted(set(R.get(A, {})) & set(R.get(C, {})))
    L = [f"# v7b: 8B actor, change-of-mind stories ({len({k[0] for k in keys})} stories x 3 wordings = {len(keys)} tests per bot)", "",
         "| bot | success | off-goal / test | extra hand-offs | 8B tokens / test | bot time / test (s) | agent errors |", "|---|---|---|---|---|---|---|"]
    for s, lab in ((A, "(a) 8B alone"), (C, "(c) System 1 note → 8B")):
        succ = sum(R[s][k]["success"] for k in keys)
        L.append(f"| {lab} | {succ}/{len(keys)} = {succ / max(len(keys), 1):.3f} | {mean(R[s][k]['offgoal'] for k in keys):.2f} | "
                 f"{sum(1 for k in keys if R[s][k]['hand_done'] and not R[s][k]['hand_exp'])} | {mean(R[s][k]['tok'] for k in keys):.0f} | "
                 f"{mean(R[s][k]['time'] for k in keys):.1f} | {sum(R[s][k]['err'] for k in keys)} |")
    w, l, p = mcnemar(R, C, A, keys)
    lo, hi = cluster_ci(R, C, A, keys)
    L += ["", "## Pre-registered", "",
          f"- H7b success c vs a: wins {w}, losses {l}, McNemar p = {p:.3f}, cluster 95% CI {lo:+.3f} .. {hi:+.3f} → "
          f"{'BETTER (not luck)' if p < 0.05 and lo > 0 else 'no clear difference'}"]
    R6 = {}
    for part in ("S", "H"):
        for s in (A, C):
            for fp in glob.glob(os.path.join(ROOT, "results", f"v6_{part}", s, "*_r[123].json")):
                Lg = json.load(open(fp, encoding="utf-8"))
                if Lg["gold"]["goal_change"]:
                    R6.setdefault(s, {})[(Lg["scenario_id"], Lg["round"])] = score(Lg)["success"]
    if R6:
        k6 = [k for k in keys if k in R6.get(A, {}) and k in R6.get(C, {})]
        L.append(f"- context (v6, 27B actor, same tests): a {sum(R6[A][k] for k in k6)}/{len(k6)}, c {sum(R6[C][k] for k in k6)}/{len(k6)}")
    out = "\n".join(L) + "\n"
    open(os.path.join(ROOT, "results", "v7b_summary.md"), "w", encoding="utf-8").write(out)
    print(out)
    demo = {"c_wins_all_3": [], "c_wins_2_of_3": [], "a_wins_any": []}
    for i in sorted({k[0] for k in keys}):
        d = [R[C][(i, r)]["success"] - R[A][(i, r)]["success"] for r in (1, 2, 3) if (i, r) in R[A] and (i, r) in R[C]]
        if d.count(1) == 3:
            demo["c_wins_all_3"].append(i)
        elif d.count(1) == 2 and -1 not in d:
            demo["c_wins_2_of_3"].append(i)
        if -1 in d:
            demo["a_wins_any"].append(i)
    json.dump(demo, open(os.path.join(ROOT, "results", "v7b_demo_cases.json"), "w"), indent=1)
    print("demo:", demo)


if __name__ == "__main__":
    main()
