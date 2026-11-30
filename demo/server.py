"""Live demo: chat with the agent and watch its decision trace (XAI panel).

  python demo/server.py --setup stayongoal --port 7860
  open http://localhost:7860   (from a laptop: ssh -L 7860:localhost:7860 <a100-host>)

The demo database merges the databases of S01-S50 and H01-H40, so any order / reservation id from
data/scenarios.json or data/hard_scenarios.json works.
  python demo/server.py --setup stayongoal_v4 --compare --port 18040   # perception panel: System 1 vs 27B
"""
import argparse
import json
import os
import sys
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi import FastAPI  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from pydantic import BaseModel  # noqa: E402
import uvicorn  # noqa: E402

from stayongoal.agents import Agent, SETUPS  # noqa: E402
from stayongoal.env import Environment  # noqa: E402
from stayongoal.runner import ROOT, load_config, make_clients  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--setup", default="stayongoal_v4", choices=SETUPS)
ap.add_argument("--port", type=int, default=7860)
ap.add_argument("--mock", action="store_true")
ap.add_argument("--compare", action="store_true",
                help="setup c-v4: also ask the 27B monitor each turn and show its answer/latency (never acted on)")
A = ap.parse_args()

CFG, TH = load_config()
CFG["demo_compare"] = A.compare
CLIENTS = make_clients(CFG, mock=A.mock)
SCEN = []
for name in ("scenarios.json", "hard_scenarios.json"):  # demo db: S01-S50 + H01-H40
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        SCEN += json.load(f)
DB = {"orders": {}, "reservations": {}, "flights": []}
for s in SCEN:
    DB["orders"].update(s["db"].get("orders", {}))
    DB["reservations"].update(s["db"].get("reservations", {}))
    DB["flights"] += [x for x in s["db"].get("flights", []) if x not in DB["flights"]]
SESS = {}
app = FastAPI()


class NewReq(BaseModel):
    setup: str = A.setup


class ChatReq(BaseModel):
    session_id: str
    message: str


@app.get("/")
def index():
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))


@app.get("/api/info")
def info():
    return {"setup": A.setup, "thresholds": TH, "system1": CFG["system1"]["model"],
            "system2": CFG["system2"]["model"],
            "examples": [{"id": s["id"], "text": s["opening_message"], "category": s["category"]} for s in SCEN]}


@app.post("/api/session")
def new_session(req: NewReq):
    sid = uuid.uuid4().hex[:8]
    s2, _, s1 = CLIENTS
    SESS[sid] = {"agent": Agent(req.setup, s2, s1, TH, CFG), "env": Environment(DB), "turn": 0}
    return {"session_id": sid, "setup": req.setup}


@app.post("/api/chat")
def chat(req: ChatReq):
    st = SESS[req.session_id]
    ag, env = st["agent"], st["env"]
    n0, c0 = len(ag.trace), len(ag.calls)
    t0 = time.perf_counter()
    reply, ended = ag.respond(req.message, st["turn"], env)
    dt = time.perf_counter() - t0
    st["turn"] += 1
    calls = ag.calls[c0:]
    return {"reply": reply, "ended": ended or env.transferred, "goal": ag.goal, "goal_log": ag.goal_log,
            "trace": ag.trace[n0:], "turn_time_s": round(dt, 3),
            "s1_time_s": round(sum(c["latency_s"] for c in calls if c["who"] == "system1"), 3),
            "s2_time_s": round(sum(c["latency_s"] for c in calls if c["who"] == "system2"), 3),
            "s2_calls": sum(1 for c in calls if c["who"] == "system2"),
            "s1_calls": sum(1 for c in calls if c["who"] == "system1"),
            "cmp_time_s": round(sum(c["latency_s"] for c in calls if c["purpose"] == "compare"), 3),
            "cmp_tokens": sum(c["prompt_tokens"] + c["completion_tokens"] for c in calls if c["purpose"] == "compare"),
            "s2_calls_act": sum(1 for c in calls if c["who"] == "system2" and c["purpose"] != "compare")}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=A.port)  # shared server: localhost only, open via ssh -L
