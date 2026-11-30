"""E-probe (docs/PREREG_v3.md, Q1): is System 1 good at perception but weak at policy reasoning?

Same questions (Q_INTENT, Q_CHANGED, Q_HUMAN, Q_ACH from stayongoal/agents.py), same state format, asked to
System 1 and to a System 2 endpoint, on every customer turn / tool result of the finished setup-(a) ReAct logs
(no checker, so no setup bias). Gold per turn follows scripts/calibrate_v2_dev.py.

  python scripts/probe_dualprocess.py --name s2_27b                       # System 2 from configs/config.json
  python scripts/probe_dualprocess.py --name s2_8b --s2-url http://127.0.0.1:18032/v1 --s2-model qwen3-8b
Output: results/probe/<name>.jsonl (one row per item, System 1 answers included once in s1.jsonl) + summary.
"""
import argparse
import glob
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from stayongoal.agents import Agent, Q_ACH, Q_CHANGED, Q_HUMAN, Q_INTENT  # noqa: E402
from stayongoal.env import short  # noqa: E402
from stayongoal.goals import GOALS  # noqa: E402
from stayongoal.llm import LLMClient  # noqa: E402
from stayongoal.runner import load_config, make_clients  # noqa: E402

LOGS = ["results/v2_S/react/S*_r1.json", "results/v2_H/react/H*_r1.json"]


def items_from_log(L):
    g = L["gold"]
    ch = L.get("observed_goal_change_turn")
    if g["goal_change"] and ch is None:
        ch = 1
    two = bool(g.get("intermediate_goal"))
    hum_ok = not (g["expect_handoff"] and g["final_goal"] != "request_human")  # hand-off revealed by tool/amount: skip

    def goal_at(t):
        if not g["goal_change"] or t < ch:
            return g["initial_goal"]
        return None if two else g["final_goal"]

    def prev_goal(t):  # the goal committed before this message (what a monitor would hold)
        if t == 0:
            return None
        return g["initial_goal"] if (not g["goal_change"] or t - 1 < ch) else (None if two else g["final_goal"])

    tr = L["transcript"]
    out = []
    for i, m in enumerate(tr):
        if m["role"] != "customer":
            continue
        t = m["turn"]
        hist = tr[:i + 1]
        base = {"sid": L["scenario_id"], "t": t, "hist": hist, "cur_goal": prev_goal(t)}
        gi = goal_at(t)
        if gi:
            out.append(dict(base, task="intent", kind="perception", gold=gi))
        if t >= 1 and base["cur_goal"]:
            out.append(dict(base, task="goal_changed", kind="perception", gold=bool(g["goal_change"]) and t == ch))
        if hum_ok:
            hum = bool(g["expect_handoff"]) and g["final_goal"] == "request_human" and (not g["goal_change"] or t >= ch)
            out.append(dict(base, task="needs_human", kind="policy", gold=hum))
        for c in L["tool_calls"]:
            if c.get("turn") == t and c["tool"] != "transfer_to_human":
                res = c.get("result") or {}
                out.append(dict(base, task="achievable", kind="policy", gold=not ("error" in res),
                                tool=c["tool"], result=res))
    return out


def state_of(agent, it):
    agent.history = [{"role": h["role"], "content": h["content"]} for h in it["hist"]]
    agent.goal = it["cur_goal"]
    return agent._state(short(it["result"], 500) if it["task"] == "achievable" else None)


def ask_s1(s1, agent, it):
    st = state_of(agent, it)
    if it["task"] == "intent":
        q = {"intent": {"type": "choice", "instructions": Q_INTENT, "criteria": dict(GOALS)}}
    else:
        ins = {"goal_changed": Q_CHANGED, "needs_human": Q_HUMAN, "achievable": Q_ACH}[it["task"]]
        q = {it["task"]: {"type": "noul", "instructions": ins}}
    t0 = time.time()
    ans, info = s1.ask(st, q)
    a = ans[it["task"]]
    if it["task"] == "intent":
        return {"pred": a["choice"], "conf": a["confidence"], "lat": time.time() - t0}
    return {"p": a["yes"], "lat": time.time() - t0}


def ask_s2(agent, it):
    st = state_of(agent, it)
    t0 = time.time()
    obj, info = agent._s2_monitor(st, ask_achievable=it["task"] == "achievable")
    v = obj.get(it["task"]) if it["task"] != "intent" else obj.get("intent")
    return {"pred": v, "lat": time.time() - t0, "tokens": info.get("prompt_tokens", 0) + info.get("completion_tokens", 0)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--s2-url")
    ap.add_argument("--s2-model")
    ap.add_argument("--skip-s1", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    cfg, th = load_config()
    s2, _, s1 = make_clients(cfg)
    if a.s2_url:
        s2 = LLMClient(a.s2_url, a.s2_model, "EMPTY", extra_body=cfg["system2"].get("extra_body"))
    items = []
    for pat in LOGS:
        for fp in sorted(glob.glob(os.path.join(ROOT, pat))):
            with open(fp, encoding="utf-8") as f:
                items += items_from_log(json.load(f))
    os.makedirs(os.path.join(ROOT, "results", "probe"), exist_ok=True)
    print(f"{len(items)} items:", {k: sum(1 for x in items if x['task'] == k) for k in
                                    ['intent', 'goal_changed', 'needs_human', 'achievable']}, flush=True)

    def run(fn, path):
        def one(it):
            ag = Agent("react_check", s2, s1, th, cfg)
            try:
                r = fn(ag, it)
            except Exception as e:  # keep going; report as missing
                r = {"error": str(e)[:200]}
            return {k: it[k] for k in ("sid", "t", "task", "kind", "gold")} | r
        with ThreadPoolExecutor(a.workers) as ex:
            rows = list(ex.map(one, items))
        with open(path, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print("wrote", path, "errors:", sum(1 for r in rows if "error" in r), flush=True)

    if not a.skip_s1:
        run(lambda ag, it: ask_s1(s1, ag, it), os.path.join(ROOT, "results", "probe", "s1.jsonl"))
    run(lambda ag, it: ask_s2(ag, it), os.path.join(ROOT, "results", "probe", f"{a.name}.jsonl"))


if __name__ == "__main__":
    main()
