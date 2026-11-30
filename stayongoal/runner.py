"""Run one conversation (episode) = one scenario x one setup x one round, and log everything."""
import json
import os
import time

from .agents import Agent
from .env import Environment
from .llm import LLMClient, MockLLM
from .simulator import CustomerSimulator, ScriptedCustomer
from .system1 import MockSystem1, System1Client

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_config(path=None):
    path = path or os.path.join(ROOT, "configs", "config.json")
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    th_path = os.path.join(ROOT, cfg["thresholds_file"])
    with open(th_path, encoding="utf-8") as f:
        th = json.load(f)
    v2_path = os.path.join(ROOT, cfg.get("thresholds_v2_file", "configs/thresholds_v2.json"))
    if os.path.exists(v2_path):  # only used by setup stayongoal_v2
        with open(v2_path, encoding="utf-8") as f:
            th["v2"] = json.load(f)
    return cfg, th


def make_clients(cfg, mock=False):
    if mock:
        return MockLLM("agent"), MockLLM("sim"), MockSystem1()
    s2c, simc, s1c = cfg["system2"], cfg["simulator"], cfg["system1"]
    s2 = LLMClient(s2c["base_url"], s2c["model"], s2c.get("api_key", "EMPTY"), extra_body=s2c.get("extra_body"))
    sim = LLMClient(simc["base_url"], simc["model"], simc.get("api_key", "EMPTY"), extra_body=simc.get("extra_body"))
    s1 = System1Client(s1c["base_url"], s1c["model"])
    return s2, sim, s1


def run_episode(scenario, setup, round_idx, clients, cfg, th):
    s2, sim_llm, s1 = clients
    env = Environment(scenario["db"])
    agent = Agent(setup, s2, s1, th, cfg)
    if scenario.get("script"):  # v6: fixed customer script, identical for every setup
        sim = ScriptedCustomer(scenario["script"])
        msg = sim.opening()
    else:
        sim = CustomerSimulator(sim_llm, scenario, temperature=cfg.get("simulator_temperature", 0.8),
                                seed=1000 * round_idx + int(scenario["id"][1:]))
        msg = scenario["opening_message"]
    transcript, agent_time, end_reason, gold_change_turn = [], 0.0, "max_turns", None
    t_start = time.perf_counter()
    for turn in range(cfg.get("max_customer_turns", 10)):
        transcript.append({"turn": turn, "role": "customer", "content": msg})
        t0 = time.perf_counter()
        try:
            reply, ended = agent.respond(msg, turn, env)
        except Exception as e:  # keep the experiment running; the error is logged
            reply, ended, end_reason = f"[agent error: {e}]", True, "agent_error"
        agent_time += time.perf_counter() - t0
        transcript.append({"turn": turn, "role": "agent", "content": reply})
        if ended or env.transferred:
            end_reason = "transferred" if env.transferred else end_reason
            break
        out = sim.next(reply)
        if out is None:
            end_reason = "simulator_error"
            break
        if out["goal_change_now"] and gold_change_turn is None:
            gold_change_turn = turn + 1
        if out.get("script_end"):
            end_reason = "script_end"
            break
        if out["done"]:
            transcript.append({"turn": turn + 1, "role": "customer", "content": out["message"]})
            end_reason = "customer_done"
            break
        msg = out["message"]
    return {
        "scenario_id": scenario["id"], "category": scenario["category"], "lang": scenario["lang"],
        "setup": setup, "round": round_idx, "end_reason": end_reason,
        "agent_time_s": round(agent_time, 4), "wall_time_s": round(time.perf_counter() - t_start, 4),
        "transcript": transcript, "trace": agent.trace, "goal_log": agent.goal_log,
        "tool_calls": env.calls, "writes": env.writes, "transferred": env.transferred,
        "loop_events": agent.loop_events, "agent_calls": agent.calls, "sim_calls": sim.calls,
        "observed_goal_change_turn": gold_change_turn, "gold": scenario["gold"],
        "script": scenario.get("script"), "script_variant": scenario.get("script_variant"),
        "thresholds": th, "models": {"system2": getattr(s2, "model", "?"), "system1": cfg["system1"]["model"]},
    }
