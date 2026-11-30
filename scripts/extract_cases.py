"""Pull the showcase cases (v6 logs: same customer script for all 3 bots) into promo/showcase/cases.json."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from stayongoal.metrics import score
CASES = {"H10": 1, "S01": 1, "S41": 1, "S29": 2}  # story -> wording (round)
SET = ["react", "react_check", "stayongoal_v4"]
out = {}
for sid, rnd in CASES.items():
    part = "S" if sid[0] == "S" else "H"
    out[sid] = {}
    for s in SET:
        L = json.load(open(os.path.join(ROOT, "results", f"v6_{part}", s, f"{sid}_r{rnd}.json"), encoding="utf-8"))
        m = score(L)
        s2 = [c for c in L["agent_calls"] if c["who"] == "system2"]
        turns = {}
        for t in L["transcript"]:
            turns.setdefault(t["turn"], {"turn": t["turn"], "customer": "", "agent": "", "tools": [], "goal": None})
            turns[t["turn"]][t["role"]] = t["content"]
        for c in L["tool_calls"]:
            if c["tool"] in ("reply_to_customer",):
                continue
            r = c.get("result")
            err = r.get("error") if isinstance(r, dict) else None
            turns.setdefault(c["turn"], {"turn": c["turn"], "customer": "", "agent": "", "tools": [], "goal": None})
            turns[c["turn"]]["tools"].append({"tool": c["tool"], "args": c.get("args"), "error": err})
        for e in L["trace"]:
            if e["kind"] == "perceive":
                d = e["detail"]
                turns[e["turn"]]["goal"] = {"goal": d["goal"], "conf": d["confidence"], "changed": d["goal_changed"],
                                            "by": "System 1", "ms": round(e["latency_s"] * 1000)}
        if s == "react_check":
            for g in L["goal_log"]:
                turns[g["turn"]]["goal"] = {"goal": g["goal"], "conf": g["confidence"], "by": "27B", "changed": g["turn"] > 0}
        out[sid][s] = {"wording": rnd, "category": L["category"], "lang": L["lang"], "gold": L["gold"], "success": m["success"],
                       "end": L["end_reason"], "transferred": bool(L.get("transferred")),
                       "tokens": sum(c["prompt_tokens"] + c["completion_tokens"] for c in s2), "s2calls": len(s2),
                       "time": round(L["agent_time_s"], 1), "turns": [turns[k] for k in sorted(turns)]}
json.dump(out, open(os.path.join(ROOT, "promo", "showcase", "cases.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
