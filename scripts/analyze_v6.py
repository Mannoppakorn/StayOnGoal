"""Score v6 (docs/PREREG_v6.md): fixed customer scripts, 3 wordings, S + H, setups a / b / c.

Reads results/v6_{S,H}/<setup>/<id>_r{1,2,3}.json (round = wording). Writes
  results/v6_summary.md        main table, Q1 / Q2 / hand-off tests (McNemar exact + cluster bootstrap CI)
  results/v6_demo_cases.json   stories where the bots differ in the SAME way in all 3 wordings (for the live demo)
"""
import glob
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from stayongoal.metrics import score  # noqa: E402

SETUPS = [("react", "(a) ReAct"), ("react_check", "(b) 27B check"), ("stayongoal_v4", "(c) System 1 → 27B")]
A, B, C = "react", "react_check", "stayongoal_v4"


def load():
    R = {}  # R[setup][(id, round)] = row
    for part in ("S", "H"):
        for s, _ in SETUPS:
            for fp in glob.glob(os.path.join(ROOT, "results", f"v6_{part}", s, "*_r[123].json")):
                L = json.load(open(fp, encoding="utf-8"))
                m = score(L)
                s2 = [c for c in L["agent_calls"] if c["who"] == "system2"]
                R.setdefault(s, {})[(L["scenario_id"], L["round"])] = {
                    "success": m["success"], "change": bool(L["gold"]["goal_change"]),
                    "hand_exp": bool(L["gold"]["expect_handoff"]), "hand_done": bool(L["transferred"]),
                    "offgoal": m["off_goal_actions"], "loops": L["loop_events"], "tok": sum(
                        c["prompt_tokens"] + c["completion_tokens"] for c in s2),
                    "s2calls": len(s2), "time": L["agent_time_s"], "end": L["end_reason"]}
    return R


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


def mcnemar(R, x, y, keys):
    """exact two-sided McNemar on paired success: x wins / y wins."""
    w = sum(1 for k in keys if R[x][k]["success"] > R[y][k]["success"])
    l = sum(1 for k in keys if R[x][k]["success"] < R[y][k]["success"])
    n = w + l
    p = 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(0, min(w, l) + 1)) / 2 ** n)
    return w, l, p


def cluster_ci(R, x, y, keys, field="success", n=2000):
    """bootstrap 95% CI of mean(x) - mean(y), resampling STORIES (all 3 wordings of a story move together)."""
    by = {}
    for k in keys:
        by.setdefault(k[0], []).append(k)
    ids = sorted(by)
    rnd = random.Random(13)
    out = []
    for _ in range(n):
        smp = [k for i in (rnd.choice(ids) for _ in ids) for k in by[i]]
        out.append(mean(R[x][k][field] for k in smp) - mean(R[y][k][field] for k in smp))
    out.sort()
    return out[int(0.025 * n)], out[int(0.975 * n)]


def main():
    R = load()
    keys = sorted(set.intersection(*[set(R.get(s, {})) for s, _ in SETUPS]))
    n_story = len({k[0] for k in keys})
    sub = {"all": keys, "change": [k for k in keys if R[A][k]["change"]],
           "S": [k for k in keys if k[0][0] == "S"], "H": [k for k in keys if k[0][0] == "H"]}
    L = [f"# v6: fixed customer scripts ({n_story} stories × 3 wordings = {len(keys)} tests per bot)", ""]
    for name, ks in sub.items():
        L += [f"## {name} ({len(ks)} tests)", "",
              "| bot | success | off-goal / test | loops / test | 27B calls / test | 27B tokens / test | bot time / test (s) |",
              "|---|---|---|---|---|---|---|"]
        for s, lab in SETUPS:
            g = lambda f, d=2: f"{mean(R[s][k][f] for k in ks):.{d}f}"
            succ = sum(R[s][k]["success"] for k in ks)
            L.append(f"| {lab} | {succ}/{len(ks)} = {succ / max(len(ks), 1):.3f} | {g('offgoal')} | {g('loops')} | "
                     f"{g('s2calls', 1)} | {g('tok', 0)} | {g('time', 1)} |")
        L.append("")
    # success per wording (does the gap hold in every wording?)
    L += ["## Success per wording", "", "| bot | wording 1 | wording 2 | wording 3 |", "|---|---|---|---|"]
    for s, lab in SETUPS:
        L.append(f"| {lab} | " + " | ".join(
            f"{sum(R[s][k]['success'] for k in keys if k[1] == r)}/{sum(1 for k in keys if k[1] == r)}" for r in (1, 2, 3)) + " |")
    # pre-registered tests
    L += ["", "## Pre-registered tests", ""]
    for name, ks, pairs in [("Q1 (change-of-mind tests)", sub["change"], [(B, A), (C, A)]),
                            ("Q1 secondary (all tests)", keys, [(B, A), (C, A)])]:
        for x, y in pairs:
            w, l, p = mcnemar(R, x, y, ks)
            lo, hi = cluster_ci(R, x, y, ks)
            ok = p < 0.05 and lo > 0
            L.append(f"- {name}: {x} vs {y}: wins {w}, losses {l}, McNemar p = {p:.3f}, "
                     f"95% CI of difference {lo:+.3f} .. {hi:+.3f} → {'BETTER (not luck)' if ok else 'no clear difference'}")
    lo, hi = cluster_ci(R, C, B, keys)
    w, l, p = mcnemar(R, C, B, keys)
    L.append(f"- Q2 non-inferiority c vs b (all tests): wins {w}, losses {l}, 95% CI {lo:+.3f} .. {hi:+.3f} → "
             f"{'AS GOOD (CI inside ±0.05)' if lo > -0.05 and hi < 0.05 else 'not shown'}")
    L += ["", "## Hand-off", "", "| bot | missed (of tests that need a person) | extra (of tests that do not) |", "|---|---|---|"]
    need = [k for k in keys if R[A][k]["hand_exp"]]
    no = [k for k in keys if not R[A][k]["hand_exp"]]
    for s, lab in SETUPS:
        miss = sum(1 for k in need if not R[s][k]["hand_done"])
        extra = sum(1 for k in no if R[s][k]["hand_done"])
        L.append(f"| {lab} | {miss}/{len(need)} | {extra}/{len(no)} |")
    out = "\n".join(L) + "\n"
    open(os.path.join(ROOT, "results", "v6_summary.md"), "w", encoding="utf-8").write(out)
    print(out)

    # demo cases: same pattern in all 3 wordings
    ids = sorted({k[0] for k in keys})
    pat = {}
    for i in ids:
        ks = [(i, r) for r in (1, 2, 3)]
        if not all(k in R[A] for k in ks):
            continue
        sa, sb, sc = ([R[s][k]["success"] for k in ks] for s in (A, B, C))
        hd = [[R[s][k]["hand_done"] for k in ks] for s in (A, B, C)]
        if sa == [0, 0, 0] and sb == [1, 1, 1] and sc == [1, 1, 1]:
            pat.setdefault("q1_a_fails_bc_pass", []).append(i)
        if sb == [1, 1, 1] and sc == [1, 1, 1] and mean(R[B][k]["tok"] for k in ks) > 1.4 * mean(R[C][k]["tok"] for k in ks):
            pat.setdefault("q2_same_result_b_costs_more", []).append(i)
        if len({tuple(h) for h in hd}) > 1 and all(len(set(h)) == 1 for h in hd):
            pat.setdefault("handoff_bots_decide_differently", []).append(i)
        if sc == [0, 0, 0] and (sa == [1, 1, 1] or sb == [1, 1, 1]):
            pat.setdefault("c_fails_others_pass", []).append(i)  # honest counter-examples
    json.dump(pat, open(os.path.join(ROOT, "results", "v6_demo_cases.json"), "w"), indent=1)
    print("demo cases:", json.dumps(pat))


if __name__ == "__main__":
    main()
