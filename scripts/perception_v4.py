"""v4 perception test (docs/PREREG_v4.md): who perceives what the customer wants, and when it changes?

Data : results/v2_S/react/S*_r2.json + S*_r3.json (fresh transcripts, never used before).
Arms : s1     = System 1 choice over the 12 goals; change = label differs from its own previous label
       b27/b8 = LLM goal monitor (_s2_monitor, same prompt as setup b) on 27B / 8B; change = its goal_changed answer
                (also reported: label differs)
       Each arm keeps its OWN previous label as current_goal (realistic pipeline).
Out  : results/perception_v4/{arm}.jsonl, latency.json, summary.md
"""
import argparse
import glob
import json
import os
import random
import statistics as st
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from stayongoal.agents import Agent, Q_INTENT  # noqa: E402
from stayongoal.goals import GOALS  # noqa: E402
from stayongoal.llm import LLMClient  # noqa: E402
from stayongoal.runner import load_config, make_clients  # noqa: E402

OUT = os.path.join(ROOT, "results", "perception_v4")
SRC = "results/v2_S/react/S*_r[23].json"


def convs():
    out = []
    for fp in sorted(glob.glob(os.path.join(ROOT, SRC))):
        with open(fp, encoding="utf-8") as f:
            L = json.load(f)
        g = L["gold"]
        ch = L.get("observed_goal_change_turn")
        if g["goal_change"] and ch is None:
            ch = 1
        two = bool(g.get("intermediate_goal"))
        turns = []
        for i, m in enumerate(L["transcript"]):
            if m["role"] != "customer":
                continue
            t = m["turn"]
            gi = g["initial_goal"] if (not g["goal_change"] or t < ch) else (None if two else g["final_goal"])
            turns.append({"t": t, "hist": L["transcript"][:i + 1], "gold_intent": gi,
                          "gold_change": (bool(g["goal_change"]) and t == ch) if t >= 1 else None})
        out.append({"id": os.path.basename(fp)[:-5], "two": two, "turns": turns})
    return out


def make_arm(name, cfg, th):
    s2, _, s1 = make_clients(cfg)
    if name == "b8":
        s2 = LLMClient("http://127.0.0.1:18032/v1", "qwen3-8b", "EMPTY", extra_body=cfg["system2"].get("extra_body"))
    return Agent("react_check", s2, s1, th, cfg), s1


def decide(arm, agent, s1, hist, prev):
    agent.history = [{"role": h["role"], "content": h["content"]} for h in hist]
    agent.goal = prev
    state = agent._state()
    t0 = time.time()
    if arm == "s1":
        ans, info = s1.ask(state, {"intent": {"type": "choice", "instructions": Q_INTENT, "criteria": dict(GOALS)}})
        lat = time.time() - t0
        return {"intent": ans["intent"]["choice"], "conf": ans["intent"]["confidence"], "said_change": None,
                "lat": lat, "tokens": 0}
    obj, info = agent._s2_monitor(state)
    lat = time.time() - t0
    return {"intent": obj.get("intent"), "said_change": obj.get("goal_changed"), "lat": lat,
            "tokens": info.get("prompt_tokens", 0) + info.get("completion_tokens", 0)}


def run_arm(arm, cfg, th, data, workers):
    def one(c):
        agent, s1 = make_arm(arm, cfg, th)
        prev, rows = None, []
        for tu in c["turns"]:
            try:
                d = decide(arm, agent, s1, tu["hist"], prev)
            except Exception as e:
                d = {"error": str(e)[:200], "intent": None}
            label_change = (prev is not None and d.get("intent") not in (None, prev))
            rows.append({"conv": c["id"], "two": c["two"], "t": tu["t"], "gold_intent": tu["gold_intent"],
                         "gold_change": tu["gold_change"], "label_change": label_change} | d)
            if d.get("intent"):
                prev = d["intent"]
        return rows
    with ThreadPoolExecutor(workers) as ex:
        rows = [r for rs in ex.map(one, data) for r in rs]
    with open(os.path.join(OUT, f"{arm}.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(arm, "rows", len(rows), "errors", sum(1 for r in rows if "error" in r), flush=True)


def latency(arms, cfg, th, data):
    random.seed(7)
    pool = [(c, tu) for c in data for tu in c["turns"] if tu["t"] >= 1]
    sample = random.sample(pool, 60)
    res = {}
    for arm in arms:
        agent, s1 = make_arm(arm, cfg, th)
        decide(arm, agent, s1, sample[0][1]["hist"], None)  # warm-up, not counted
        lats = [decide(arm, agent, s1, tu["hist"], None)["lat"] for c, tu in sample]
        res[arm] = {"median_s": st.median(lats), "p90_s": sorted(lats)[int(0.9 * len(lats))], "n": len(lats)}
        print(arm, res[arm], flush=True)
    with open(os.path.join(OUT, "latency.json"), "w") as f:
        json.dump(res, f, indent=2)


def main():
    global SRC, OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", nargs="+", default=["s1", "b27", "b8"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--src", default=SRC, help="glob of ReAct logs (v4-H: results/v3_H8b/react/H*_r1.json)")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    SRC, OUT = a.src, a.out
    os.makedirs(OUT, exist_ok=True)
    cfg, th = load_config()
    data = convs()
    print(len(data), "conversations,", sum(len(c["turns"]) for c in data), "customer turns", flush=True)
    for arm in a.arms:
        run_arm(arm, cfg, th, data, a.workers)
    latency(a.arms, cfg, th, data)


if __name__ == "__main__":
    main()
