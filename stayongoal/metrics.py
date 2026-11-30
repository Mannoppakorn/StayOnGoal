"""Scores one episode log against its gold labels.

Metrics (per episode):
  success            expected writes all done, no forbidden write, hand-off matches expect_handoff
  handoff_correct    transferred == expect_handoff
  off_goal_actions   successful writes that are neither expected nor allowed
  loop_events        repeated identical tool calls / step-limit hits inside the agent
  steps              number of tool calls (actions) by the agent
  agent_time_s       agent-side wall time (System 1 + System 2 + tools), simulator excluded
  s2_calls / s1_calls, s2_tokens / s1_tokens
  goal_change_detected / goal_change_latency (turns)   only for goal-change scenarios
  goal_accuracy      share of customer turns where the tracked goal equals the gold goal (setups b, c)
"""
from .goals import GOAL_TOOLS


def _norm(v):
    return str(v).strip().lower().replace("#", "")


def _match(write, spec):
    if write["tool"] != spec["tool"]:
        return False
    for k, v in spec.get("args", {}).items():
        if _norm(write["args"].get(k, "")) != _norm(v) and _norm(v) not in _norm(write["args"].get(k, "")):
            return False
    return True


def score(log):
    g = log["gold"]
    writes = log["writes"]
    exp_ok = all(any(_match(w, e) for w in writes) for e in g["expected_actions"])
    forb = any(any(_match(w, f) for w in writes) for f in g["forbidden_actions"])
    handoff_ok = bool(log["transferred"]) == bool(g["expect_handoff"])
    success = exp_ok and not forb and handoff_ok and log["end_reason"] not in ("agent_error",)

    allowed = g["expected_actions"] + g["allowed_actions"]
    off_goal = sum(1 for w in writes if not any(_match(w, a) for a in allowed)
                   and not (w["tool"] == "transfer_to_human" and g["expect_handoff"]))

    s1 = [c for c in log["agent_calls"] if c["who"] == "system1"]
    s2 = [c for c in log["agent_calls"] if c["who"] == "system2"]
    n_turns = sum(1 for t in log["transcript"] if t["role"] == "agent")

    out = {
        "scenario_id": log["scenario_id"], "category": log["category"], "lang": log["lang"],
        "setup": log["setup"], "round": log["round"], "end_reason": log["end_reason"],
        "success": int(success), "handoff_expected": int(g["expect_handoff"]),
        "handoff_done": int(bool(log["transferred"])), "handoff_correct": int(handoff_ok),
        "off_goal_actions": off_goal, "loop_events": log["loop_events"],
        "steps": len(log["tool_calls"]), "agent_turns": n_turns,
        "agent_time_s": log["agent_time_s"],
        "agent_time_per_turn_s": log["agent_time_s"] / max(n_turns, 1),
        "s2_calls": len(s2), "s1_calls": len(s1),
        "s2_tokens": sum(c["prompt_tokens"] + c["completion_tokens"] for c in s2),
        "s1_tokens": sum(c["prompt_tokens"] + c["completion_tokens"] for c in s1),
        "s2_time_s": sum(c["latency_s"] for c in s2), "s1_time_s": sum(c["latency_s"] for c in s1),
        "s2_monitor_calls": sum(1 for c in s2 if c["purpose"] in ("monitor", "reconsider")),
        "has_goal_change": int(bool(g["goal_change"])),
        "goal_change_detected": None, "goal_change_latency": None, "goal_accuracy": None,
    }

    # ---- goal tracking (explicit goal exists only in setups b and c)
    change_turn = log.get("observed_goal_change_turn")
    if g["goal_change"] and change_turn is None:  # simulator did not flag; fall back to turn 1
        change_turn = 1
    if log["setup"] != "react" and n_turns:
        glog = sorted(log["goal_log"], key=lambda x: x["turn"])
        hits = 0
        for t in range(n_turns):
            cur = None
            for e in glog:
                if e["turn"] <= t:
                    cur = e["goal"]
            gold_now = g["final_goal"] if (g["goal_change"] and t >= change_turn) else g["initial_goal"]
            hits += int(cur == gold_now)
        out["goal_accuracy"] = hits / n_turns
    if g["goal_change"]:
        new = g["goal_change"]["to_goal"]
        det_turn = None
        if log["setup"] != "react":
            det_turn = next((e["turn"] for e in log["goal_log"] if e["goal"] == new and e["turn"] >= change_turn),
                            None)
        if det_turn is None:  # action-based detection (used for setup a, fallback for b/c)
            tools = set(GOAL_TOOLS.get(new, []))
            det_turn = next((c.get("turn") for c in log["tool_calls"] if c["tool"] in tools and c["ok"]
                             and c.get("turn") is not None and c["turn"] >= change_turn), None)
        out["goal_change_detected"] = int(det_turn is not None)
        out["goal_change_latency"] = (det_turn - change_turn) if det_turn is not None else None
    return out

