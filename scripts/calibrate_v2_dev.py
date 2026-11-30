"""Calibrate the stayongoal_v2 thresholds on the DEV set only (docs/PREREG_v2.md section 5).

Input : results/dev_collect/stayongoal_v2/D*_r1.json  (run with --collect: every System 1 monitor/reconsider call
        is paired with a System 2 "shadow" answer to the same question on the same state)
Output: configs/thresholds_v2.json, results/dev_collect/calibration_v2.json

Per-turn gold (from the dev gold labels + the simulator's observed change turn):
  goal at turn t      = initial_goal before the change turn, final_goal from it (two-change scenarios: turns after
                        the first change are skipped for intent, the middle goal is ambiguous)
  goal_changed at t   = scenario has a change and t == change turn (only asked when a goal exists, t >= 1)
  needs_human at t    = expect_handoff and final_goal == request_human and (no change or t >= change turn)
  achievable (tool)   = the tool result has no "error"
Rules (fixed in advance):
  tau_act, tau_abs : grid 0.05..0.95 step 0.05; among pairs whose System-1-decided intent accuracy >= 0.90,
                     take the one with the fewest escalations (ties: higher coverage of turns, then larger tau_act).
  bands [lo, hi)   : for goal_changed / needs_human / not-achievable events: System 1 decides "yes" if p >= hi,
                     "no" if p < lo, System 2 (shadow answer) inside the band. Pick the narrowest band whose
                     combined recall of positive events >= 0.95 (ties: fewer escalations, then lower false-positive
                     rate). For achievable the positive event is "not achievable" (p small), so recall is on p < lo.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRID = [round(x / 100, 2) for x in range(5, 100, 5)]
TARGET_ACC, TARGET_RECALL = 0.90, 0.95


def turns_of(log):
    g = log["gold"]
    ch = log.get("observed_goal_change_turn")
    if g["goal_change"] and ch is None:
        ch = 1
    two = bool(g.get("intermediate_goal"))
    mons, shadows, recs = {}, {}, []
    pending_shadow = []
    for e in log["trace"]:
        if e["kind"] == "shadow":
            pending_shadow.append(e)
        elif e["kind"] == "monitor" and e["by"] == "System 1":
            mons[e["turn"]] = (e["detail"], pending_shadow.pop(0)["detail"] if pending_shadow else None)
            pending_shadow = []
        elif e["kind"] == "reconsider" and e["by"] == "System 1":
            recs.append((e["detail"], pending_shadow.pop(0)["detail"] if pending_shadow else None))
            pending_shadow = []
    rows = []
    for t, (d, sh) in sorted(mons.items()):
        gold_goal = g["initial_goal"] if (not g["goal_change"] or t < ch) else g["final_goal"]
        rows.append({
            "t": t, "intent": d["intent"], "conf": d["confidence"], "abst": d.get("abstain", 0.0),
            "p_chg": d["p_goal_changed"] if t > 0 else None, "p_hum": d["p_needs_human"],
            "gold_goal": None if (two and g["goal_change"] and t >= ch) else gold_goal,
            "gold_chg": bool(g["goal_change"]) and t == ch,
            "gold_hum": bool(g["expect_handoff"]) and g["final_goal"] == "request_human"
                        and (not g["goal_change"] or t >= ch),
            "s2_intent": (sh or {}).get("intent"), "s2_chg": (sh or {}).get("goal_changed"),
            "s2_hum": (sh or {}).get("needs_human")})
    ach = [{"p": d["p_achievable"], "gold_not_ach": bool(d.get("tool_error")),
            "s2_not_ach": (None if sh is None else not sh.get("achievable", True))} for d, sh in recs]
    return rows, ach


def pick_act(rows):
    rows = [r for r in rows if r["gold_goal"]]
    best = None
    for ta in GRID:
        for tb in GRID:
            keep = [r for r in rows if r["conf"] >= ta and r["abst"] < tb]
            if len(keep) < 10:
                continue
            acc = sum(r["intent"] == r["gold_goal"] for r in keep) / len(keep)
            if acc < TARGET_ACC:
                continue
            esc = len(rows) - len(keep)
            key = (esc, -len(keep), -ta)
            if best is None or key < best[0]:
                best = (key, ta, tb, acc, len(keep) / len(rows))
    if best is None:
        return 0.95, 0.05, None, None
    return best[1], best[2], round(best[3], 4), round(best[4], 4)


def pick_band(items, p_key, gold_key, s2_key, positive_high=True):
    """Amendment A1 (PREREG section 8, decided on dev before any test run): minimise escalations + wrong positive
    decisions subject to recall >= min(0.95, recall of System 2 alone); an empty band (lo == hi) is allowed."""
    items = [x for x in items if x[p_key] is not None]
    pos = [x for x in items if x[gold_key]]
    neg = [x for x in items if not x[gold_key]]
    if not pos:  # no positive event on dev: cannot calibrate, keep the c1 default (0.5, no band)
        return 0.5, 0.5, None, None, 0.0
    s2_rec = sum(bool(x[s2_key]) for x in pos) / len(pos)
    target = min(TARGET_RECALL, s2_rec)
    best = None
    for lo in [0.0] + GRID:
        for hi in GRID + [1.01]:
            if hi < lo:
                continue

            def decide(x):
                p = x[p_key]
                if positive_high:
                    if p >= hi:
                        return True
                    if p < lo:
                        return False
                else:  # positive event = small p
                    if p < lo:
                        return True
                    if p >= hi:
                        return False
                return bool(x[s2_key])
            rec = sum(decide(x) for x in pos) / len(pos)
            if rec < target - 1e-9:
                continue
            fp = sum(decide(x) for x in neg)
            fpr = fp / len(neg) if neg else 0.0
            esc = sum(lo <= x[p_key] < hi for x in items)
            key = (esc + fp, round(hi - lo, 4))
            if best is None or key < best[0]:
                best = (key, lo, hi, rec, fpr, esc / max(len(items), 1))
    if best is None:
        return 0.0, 1.01, None, None, 1.0
    return best[1], best[2], round(best[3], 4), round(best[4], 4), round(best[5], 4)


def main():
    src = os.path.join(ROOT, "results", "dev_collect", "stayongoal_v2")
    files = sorted(glob.glob(os.path.join(src, "D*_r*.json")))
    if not files:
        sys.exit(f"no dev logs in {src}")
    rows, ach = [], []
    for fp in files:
        with open(fp, encoding="utf-8") as f:
            r, a = turns_of(json.load(f))
        rows += r
        ach += a
    ta, tb, acc, cov = pick_act(rows)
    chg = pick_band([r for r in rows if r["t"] > 0], "p_chg", "gold_chg", "s2_chg")
    hum = pick_band(rows, "p_hum", "gold_hum", "s2_hum")
    achb = pick_band(ach, "p", "gold_not_ach", "s2_not_ach", positive_high=False)
    th = {"tau_act": ta, "tau_abs": tb, "chg_lo": chg[0], "chg_hi": chg[1], "hum_lo": hum[0], "hum_hi": hum[1],
          "ach_lo": achb[0], "ach_hi": achb[1],
          "source": f"calibrate_v2_dev.py on dev D01-D30 ({len(files)} logs, {len(rows)} monitor turns, "
                    f"{len(ach)} reconsider calls); rules in docs/PREREG_v2.md section 5"}
    report = {"n_logs": len(files), "n_turns": len(rows), "n_reconsider": len(ach),
              "intent": {"tau_act": ta, "tau_abs": tb, "acc_when_system1_decides": acc, "coverage": cov},
              "goal_changed": dict(zip(["lo", "hi", "recall", "fpr", "escalation_rate"], chg)),
              "needs_human": dict(zip(["lo", "hi", "recall", "fpr", "escalation_rate"], hum)),
              "achievable": dict(zip(["lo", "hi", "recall_not_achievable", "fpr", "escalation_rate"], achb)),
              "thresholds": th}
    with open(os.path.join(ROOT, "configs", "thresholds_v2.json"), "w", encoding="utf-8") as f:
        json.dump(th, f, indent=2)
    with open(os.path.join(ROOT, "results", "dev_collect", "calibration_v2.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
