"""Score v5 (docs/PREREG_v5.md): System 1 perceives, 27B acts. Reads results/v5_{S,H}/<setup>/*_r5.json.
Writes results/v5_summary.md (E1-E5, bootstrap 95% CI by scenario, A3 tool-error subset)."""
import glob
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from stayongoal.metrics import score  # noqa: E402

SETUPS = [("react", "(a) ReAct"), ("react_check", "(b) LLM check"), ("stayongoal_v4", "(c) StayOnGoal v4")]


def load():
    R = {}
    for part in ("S", "H"):
        for s, _ in SETUPS:
            for fp in sorted(glob.glob(os.path.join(ROOT, "results", f"v5_{part}", s, "*_r5.json"))):
                L = json.load(open(fp, encoding="utf-8"))
                m = score(L)
                calls = L["tool_calls"]
                err_idx = [i for i, c in enumerate(calls) if isinstance(c.get("result"), dict) and "error" in c["result"]
                           and c["tool"] != "transfer_to_human"]
                repeat = sum(1 for i in err_idx for c in calls[i + 1:] if c["tool"] == calls[i]["tool"]
                             and c.get("args") == calls[i].get("args"))
                s2 = [c for c in L["agent_calls"] if c["who"] == "system2"]
                R.setdefault(s, {})[L["scenario_id"]] = {
                    "part": part, "success": m["success"], "det": m.get("goal_change_detected"),
                    "hand_ok": m.get("handoff_correct"), "hand_exp": bool(L["gold"]["expect_handoff"]),
                    "hand_done": bool(L.get("transferred")), "offgoal": m["off_goal_actions"], "loops": L["loop_events"],
                    "tok": sum(c["prompt_tokens"] + c["completion_tokens"] for c in s2), "s2calls": len(s2),
                    "time": L["agent_time_s"], "tool_err": bool(err_idx), "repeat_after_err": repeat}
    return R


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def agg(R, s, ids, k):
    return mean([float(R[s][i][k]) if R[s][i][k] is not None else None for i in ids if i in R[s]])


def ci(R, a, b, ids, k, n=2000):
    random.seed(13)
    out = []
    for _ in range(n):
        smp = [random.choice(ids) for _ in ids]
        x, y = agg(R, a, smp, k), agg(R, b, smp, k)
        if x is not None and y is not None:
            out.append(x - y)
    out.sort()
    return out[int(0.025 * len(out))], out[int(0.975 * len(out))]


def main():
    R = load()
    ids = sorted(set.intersection(*[set(R[s]) for s, _ in SETUPS]))
    sets = {"S+H": ids, "S": [i for i in ids if i.startswith("S")], "H": [i for i in ids if i.startswith("H")]}
    L = [f"# v5: System 1 perceives, 27B acts ({len(ids)} scenarios x 3 setups x 1 round)", ""]
    for name, sub in sets.items():
        L += [f"## {name} ({len(sub)} scenarios)", "",
              "| setup | task success | goal-change detected | hand-off correct | off-goal / ep | loops / ep | S2 calls / ep | S2 tokens / ep | agent time / ep (s) |",
              "|---|---|---|---|---|---|---|---|---|"]
        for s, lab in SETUPS:
            f = lambda k, d=2: (lambda v: "—" if v is None else f"{v:.{d}f}")(agg(R, s, sub, k))
            L.append(f"| {lab} | {f('success')} | {f('det')} | {f('hand_ok')} | {f('offgoal')} | {f('loops')} | "
                     f"{f('s2calls', 1)} | {f('tok', 0)} | {f('time', 1)} |")
        L.append("")
    # hand-off errors
    L += ["## A2 hand-off (S+H)", "", "| setup | missed hand-off | transferred when not needed |", "|---|---|---|"]
    for s, lab in SETUPS:
        miss = sum(1 for i in ids if R[s][i]["hand_exp"] and not R[s][i]["hand_done"])
        extra = sum(1 for i in ids if not R[s][i]["hand_exp"] and R[s][i]["hand_done"])
        L.append(f"| {lab} | {miss} | {extra} |")
    # A3 tool-error subset (per setup: conversations where a tool returned an error)
    L += ["", "## A3 after a tool error (conversations with >= 1 tool error, per setup)", "",
          "| setup | n | task success | repeated the failed call (total) |", "|---|---|---|---|"]
    a3 = {}
    for s, lab in SETUPS:
        sub = [i for i in ids if R[s][i]["tool_err"]]
        a3[s] = mean([R[s][i]["success"] for i in sub])
        L.append(f"| {lab} | {len(sub)} | {'—' if a3[s] is None else f'{a3[s]:.2f}'} | {sum(R[s][i]['repeat_after_err'] for i in sub)} |")
    g = lambda s, k: agg(R, s, ids, k)
    c, a, b = "stayongoal_v4", "react", "react_check"
    ca, cb = ci(R, c, a, ids, "success"), ci(R, c, b, ids, "success")
    L += ["", "## Pre-registered hypotheses (S+H)", "",
          f"- E1 success c ≥ a − 0.03 and ≥ b − 0.03: c {g(c,'success'):.3f}, a {g(a,'success'):.3f}, b {g(b,'success'):.3f} "
          f"(c−a 95% CI {ca[0]:+.3f}..{ca[1]:+.3f}; c−b {cb[0]:+.3f}..{cb[1]:+.3f}) → "
          f"{'PASS' if g(c,'success') >= g(a,'success') - 0.03 and g(c,'success') >= g(b,'success') - 0.03 else 'FAIL'}",
          f"- E2 goal-change detected c ≥ a: {g(c,'det'):.3f} vs {g(a,'det'):.3f} → {'PASS' if g(c,'det') >= g(a,'det') else 'FAIL'}",
          f"- E3 hand-off correct c ≥ b − 0.03: {g(c,'hand_ok'):.3f} vs {g(b,'hand_ok'):.3f} → {'PASS' if g(c,'hand_ok') >= g(b,'hand_ok') - 0.03 else 'FAIL'}",
          f"- E4 S2 tokens c ≤ 0.75 × b: {g(c,'tok'):.0f} vs {0.75 * g(b,'tok'):.0f} ({g(c,'tok') / g(b,'tok'):.2f}×) → "
          f"{'PASS' if g(c,'tok') <= 0.75 * g(b,'tok') else 'FAIL'}",
          f"- E5 tool-error subset success c ≥ a − 0.05: {a3[c]:.2f} vs {a3[a]:.2f} → {'PASS' if a3[c] >= a3[a] - 0.05 else 'FAIL'}"]
    out = "\n".join(L) + "\n"
    open(os.path.join(ROOT, "results", "v5_summary.md"), "w", encoding="utf-8").write(out)
    print(out)


if __name__ == "__main__":
    main()
