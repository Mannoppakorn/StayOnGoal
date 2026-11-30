"""v9 (docs/PREREG_v9.md): a / b / c / c+ on CONCAT, SHARDED and NOISY customer scripts.

  python scripts/run_v9.py                 # full run -> results/v9/runs/<cond>/<setup>/<id>.json, then summary
  python scripts/run_v9.py --mock --limit 3
  python scripts/run_v9.py --summary-only
"""
import argparse
import glob
import json
import math
import os
import random
import statistics as st
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from stayongoal.agents import Agent  # noqa: E402
from stayongoal.agents_v9 import GateAgent, NoteAgent, TurnAgent  # noqa: E402
from stayongoal.agents_v9e import FocusAgent  # noqa: E402
from stayongoal.env import Environment  # noqa: E402
from stayongoal.metrics import score  # noqa: E402
from stayongoal.runner import load_config, make_clients  # noqa: E402

OUT = os.environ.get("V9_OUT", os.path.join(ROOT, "results", "v9"))
SETUP_NAME = {"a": "react", "b": "v9_b", "c": "v9_c", "cplus": "v9_cplus", "call": "v9b_call", "cfilt": "v9b_cfilt", "aend": "v9b_aend", "ball": "v9b_ball", "bready": "v9c_bready", "cready": "v9c_cready", "cpready": "v9c_cpready", "aturn": "v9d_aturn", "cturn": "v9d_cturn", "bturn": "v9e_bturn", "cturn2": "v9e_cturn2", "cturn3": "v9f_cturn3"}
ALL = ("a", "b", "c", "cplus", "call", "cfilt", "aend", "ball", "bready", "cready", "cpready", "aturn", "cturn", "bturn", "cturn2", "cturn3")
V9C = ("bready", "cready", "cpready")
V9B = ("call", "cfilt", "aend")
V9D = ("aturn", "cturn")
V9E = ("bturn", "cturn2", "cturn3")

# NOISY: 2 small-talk lines + 2 past-story lines (not requests). Gold labels do not change.
NOISE = {
    "th": {"talk": ["ขอโทษค่ะ รอสักครู่นะคะ มีคนกดกริ่งหน้าบ้าน", "เน็ตหลุดไปแป๊บนึงค่ะ ขอโทษนะคะ",
                    "ตอนนี้กำลังรอรถอยู่ อาจตอบช้าหน่อยนะคะ", "โอเคค่ะ แป๊บนึงนะคะ"],
           "past": ["ปีที่แล้วเคยยกเลิกออร์เดอร์กับที่นี่ทีนึง ตอนนั้นเรียบร้อยดีค่ะ",
                    "เพื่อนเคยเล่าว่าเคยเลื่อนเที่ยวบินกับสายการบินนี้ ง่ายมากเลย",
                    "เมื่อก่อนเคยคืนของไปครั้งหนึ่ง ได้เงินคืนเร็วดีค่ะ",
                    "เคยร้องเรียนไปเรื่องหนึ่งนานแล้ว ตอนนี้เรื่องนั้นจบไปแล้วค่ะ"]},
    "en": {"talk": ["Sorry, one moment please, someone is at the door.", "My connection dropped for a second, sorry.",
                    "I'm waiting for a bus, so I may reply slowly.", "OK, just a sec."],
           "past": ["Last year I cancelled an order with you once, it went fine.",
                    "A friend told me changing a flight with this airline was really easy.",
                    "I returned something once before and got my money back fast.",
                    "I filed a complaint a long time ago, that one is closed now."]},
}


def load_all():
    scs = {}
    for f in ("scenarios.json", "hard_scenarios.json"):
        for s in json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8")):
            scs[s["id"]] = s
    shards = json.load(open(os.path.join(ROOT, "data", "shards_v9.json"), encoding="utf-8"))
    return scs, shards


def make_turns(sc, shard_turns, cond):
    turns = [dict(t) for t in shard_turns]
    if cond == "concat":
        return [{"text": " ".join(t["text"] for t in turns), "change": False}]
    if cond == "noisy":
        rng = random.Random(9000 + int(sc["id"][1:]) + (0 if sc["id"][0] == "S" else 500))
        bank = NOISE["th" if sc["lang"] == "th" else "en"]
        lines = rng.sample(bank["talk"], 2) + rng.sample(bank["past"], 2)
        rng.shuffle(lines)
        # insert between message 1 and the last message (never first, never after the last)
        for ln in lines:
            pos = rng.randint(1, len(turns) - 1)
            turns.insert(pos, {"text": ln, "change": False, "noise": True})
    return turns


def lp_client(cfg, mock):
    if mock:
        return lambda it: {"pred": "change_flight", "conf": 0.8, "lat": 0.001, "tokens": 300}
    from perception_v7a import ask_lp
    return lambda it: ask_lp(cfg, it)


def run_one(sc, turns, cond, setup, clients, cfg, th, lp):
    s2, _, s1 = clients
    env = Environment(sc["db"])
    agent = (Agent("react", s2, s1, th, cfg) if setup == "a" else FocusAgent(setup, s2, s1, th, cfg)
             if setup in V9E else TurnAgent(setup, s2, s1, th, cfg)
             if setup in V9D else GateAgent(setup, s2, s1, th, cfg, lp_fn=lp)
             if setup in V9C else NoteAgent(setup, s2, s1, th, cfg, lp_fn=lp))
    transcript, end_reason, t0 = [], "script_end", time.perf_counter()
    change_turn = next((k for k, t in enumerate(turns) if t.get("change")), None)
    ended = False
    for k, t in enumerate(turns):
        transcript.append({"turn": k, "role": "customer", "content": t["text"], "noise": bool(t.get("noise"))})
        try:
            reply, ended = agent.respond(t["text"], k, env)
        except Exception as e:
            reply, ended, end_reason = f"[agent error: {e}]", True, "agent_error"
        transcript.append({"turn": k, "role": "agent", "content": reply})
        if ended or env.transferred:
            break
    if setup not in ("a",) + V9D + V9E and not ended and not env.transferred:
        try:
            reply, ended = agent.finish(len(turns), env)
            transcript.append({"turn": len(turns), "role": "agent", "content": reply, "final_action": True})
        except Exception as e:
            end_reason = "agent_error"
            transcript.append({"turn": len(turns), "role": "agent", "content": f"[agent error: {e}]"})
    if env.transferred:
        end_reason = "transferred"
    return {
        "scenario_id": sc["id"], "category": sc["category"], "lang": sc["lang"], "setup": SETUP_NAME[setup],
        "v9_setup": setup, "cond": cond, "round": 1, "end_reason": end_reason,
        "agent_time_s": round(time.perf_counter() - t0, 4), "transcript": transcript, "trace": agent.trace,
        "goal_log": agent.goal_log, "tool_calls": env.calls, "writes": env.writes, "transferred": env.transferred,
        "loop_events": agent.loop_events, "agent_calls": agent.calls, "observed_goal_change_turn": change_turn,
        "gold": sc["gold"], "script": turns, "instruction": getattr(agent, "instruction", None),
        "n_escalations": getattr(agent, "n_escalations", 0), "n_acts": getattr(agent, "n_acts", None), "n_skips": getattr(agent, "n_skips", None), "scopes": getattr(agent, "scopes", None), "n_hidden": getattr(agent, "n_hidden", None), "thresholds": th,
    }


def jobs(ids, v9b=False, ball=False, v9c=False, v9d=False, v9e=False, v9f=False):
    if v9f:  # PREREG_v9.md, v9f section: c-turn3 only, NOISY first
        return [(i, c, "cturn3") for c in ("noisy", "sharded") for i in ids]
    if v9e:  # PREREG_v9.md, v9e section: NOISY first (primary), then SHARDED (secondary)
        return [(i, c, s) for c in ("noisy", "sharded") for s in ("bturn", "cturn2") for i in ids]
    if v9d:  # PREREG_v9.md, v9d section: NOISY first (primary), then SHARDED (secondary)
        return [(i, c, s) for c in ("noisy", "sharded") for s in V9D for i in ids]
    if v9c:  # PREREG_v9.md, v9c section
        return [(i, c, s) for c in ("sharded", "noisy") for s in V9C for i in ids]
    if ball:  # PREREG_v9.md, v9b addendum: b-all
        return [(i, c, "ball") for c in ("sharded", "noisy") for i in ids]
    if v9b:  # PREREG_v9.md, v9b section
        return [(i, c, s) for c in ("sharded", "noisy") for s in V9B for i in ids]
    out = [(i, "concat", "a") for i in ids]
    out += [(i, c, s) for c in ("sharded", "noisy") for s in ("a", "b", "c", "cplus") for i in ids]
    return out


def path(cond, setup, sid):
    return os.path.join(OUT, "runs", cond, setup, f"{sid}.json")


# ------------------------------------------------------------------ analysis
def mcnemar(w, l):
    n = w + l
    if n == 0:
        return 1.0
    k = min(w, l)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def times(log):
    """Response time per customer turn = all model calls in that turn (System 1 + 27B), seconds.
    final = the last turn that has any model call (end bots: the act at the end; every-turn bots: the last message)."""
    t = {}
    for ev in log["trace"]:
        if ev.get("latency_s"):
            t[int(ev["turn"])] = t.get(int(ev["turn"]), 0.0) + float(ev["latency_s"])
    n = sum(1 for x in log["transcript"] if x["role"] == "customer")
    per = [t.get(k, 0.0) for k in range(n)]
    return {"final_s": t[max(t)] if t else 0.0, "mean_turn_s": st.mean(per) if per else 0.0, "total_s": sum(t.values())}


def act_tokens(log):
    """27B tokens split by turn: turns where a tool other than reply ran ("action turns") vs reply-only turns.
    Secondary measure asked by the owner; the main measure is always the total."""
    act_turns = {int(c["turn"]) for c in log["tool_calls"] if c.get("turn") is not None}
    # agent_calls have no turn field: pair system2 calls with their trace events (same order)
    s2 = [c for c in log["agent_calls"] if c["who"] == "system2"]
    ev2 = [e for e in log["trace"] if e.get("kind") in ("action", "error") or (e.get("kind") == "note" and e.get("by") == "System 2")]
    if len(ev2) != len(s2):
        return {"act_tokens": None, "reply_tokens": None}
    a = r = 0
    for e, c in zip(ev2, s2):
        t = c["prompt_tokens"] + c["completion_tokens"]
        if int(e["turn"]) in act_turns:
            a += t
        else:
            r += t
    return {"act_tokens": a, "reply_tokens": r}


def summarize(ids=None):
    rows = {}
    for cond in ("concat", "sharded", "noisy"):
        for setup in ALL:
            d = os.path.join(OUT, "runs", cond, setup)
            if not os.path.isdir(d):
                continue
            for f in sorted(os.listdir(d)):
                log = json.load(open(os.path.join(d, f), encoding="utf-8"))
                m = score(log)
                gl = sorted(log["goal_log"], key=lambda x: x["turn"])
                m["final_goal_ok"] = int(bool(gl) and gl[-1]["goal"] == log["gold"]["final_goal"]) if setup != "a" else None
                m["n_escalations"] = log.get("n_escalations", 0)
                m.update(times(log))
                m["failed_tools"] = sum(1 for c in log["tool_calls"] if not c.get("ok", True))
                m["n_tool_calls"] = len(log["tool_calls"])
                m.update(act_tokens(log))
                m["n_customer_msgs"] = sum(1 for t in log["transcript"] if t["role"] == "customer")
                rows[(cond, setup, log["scenario_id"])] = m
    common = sorted({k[2] for k in rows})
    L = ["# v9 summary (docs/PREREG_v9.md)", "",
         "| cond | setup | n | success | 27B tokens median | 27B tokens total | agent time median (s) | final goal ok | escalated msgs |",
         "|---|---|---|---|---|---|---|---|---|"]
    def get(cond, setup):
        return {sid: rows[(cond, setup, sid)] for sid in common if (cond, setup, sid) in rows}
    for cond in ("concat", "sharded", "noisy"):
        for setup in ALL:
            r = get(cond, setup)
            if not r:
                continue
            v = list(r.values())
            fg = [x["final_goal_ok"] for x in v if x["final_goal_ok"] is not None]
            esc = sum(x["n_escalations"] for x in v)
            nm = sum(x["n_customer_msgs"] for x in v)
            L.append(f"| {cond} | {setup} | {len(v)} | {sum(x['success'] for x in v)} | "
                     f"{st.median(x['s2_tokens'] for x in v):.0f} | {sum(x['s2_tokens'] for x in v)} | "
                     f"{st.median(x['agent_time_s'] for x in v):.1f} | {sum(fg) if fg else '—'} | "
                     f"{f'{esc}/{nm}' if setup == 'cplus' else '—'} |")

    def pair(c1, s1_, c2, s2_):
        a, b = get(c1, s1_), get(c2, s2_)
        ks = sorted(set(a) & set(b))
        w = sum(1 for k in ks if a[k]["success"] and not b[k]["success"])
        l = sum(1 for k in ks if b[k]["success"] and not a[k]["success"])
        return len(ks), w, l, mcnemar(w, l)

    L += ["", "## Pre-registered tests (paired, McNemar exact two-sided)", ""]
    n, w, l, p = pair("concat", "a", "noisy", "a")
    L.append(f"- **H9-1** a CONCAT vs a NOISY: n={n}, CONCAT-only wins {w}, NOISY-only wins {l}, p={p:.4f} → "
             f"{'PASS' if p < 0.05 and w > l else 'not passed'}")
    n, w, l, p = pair("noisy", "b", "noisy", "a")
    L.append(f"- **H9-2** b NOISY vs a NOISY: n={n}, b-only {w}, a-only {l}, p={p:.4f} → "
             f"{'PASS' if p < 0.05 and w > l else 'not passed'}")
    cp, aa = get("noisy", "cplus"), get("noisy", "a")
    if cp and aa:
        ks = sorted(set(cp) & set(aa))
        sc_, sa = sum(cp[k]["success"] for k in ks), sum(aa[k]["success"] for k in ks)
        tc, ta = st.median(cp[k]["s2_tokens"] for k in ks), st.median(aa[k]["s2_tokens"] for k in ks)
        ok = sc_ >= sa and tc <= ta / 3
        L.append(f"- **H9-3** c+ NOISY vs a NOISY: success {sc_} vs {sa}; median 27B tokens {tc:.0f} vs {ta:.0f} "
                 f"(ratio {tc / ta if ta else float('nan'):.2f}) → {'PASS' if ok else 'not passed'}")
    L += ["", "## Secondary (not criteria)", ""]
    for (c1, s1_, c2, s2_) in [("concat", "a", "sharded", "a"), ("sharded", "b", "sharded", "a"),
                               ("sharded", "cplus", "sharded", "a"), ("noisy", "c", "noisy", "a"),
                               ("noisy", "cplus", "noisy", "b"), ("noisy", "cplus", "noisy", "c"),
                               ("sharded", "a", "noisy", "a")]:
        n, w, l, p = pair(c1, s1_, c2, s2_)
        L.append(f"- {s1_} {c1.upper()} vs {s2_} {c2.upper()}: n={n}, first-only {w}, second-only {l}, p={p:.3f}")
    # change-of-mind subset and S/H split
    L += ["", "## Subsets (success count)", "", "| cond | setup | goal-change stories | no change | S set | H set |", "|---|---|---|---|---|---|"]
    for cond in ("concat", "sharded", "noisy"):
        for setup in ALL:
            r = get(cond, setup)
            if not r:
                continue
            gc = [x for x in r.values() if x["has_goal_change"]]
            ng = [x for x in r.values() if not x["has_goal_change"]]
            S = [x for k, x in r.items() if k.startswith("S")]
            H = [x for k, x in r.items() if k.startswith("H")]
            f = lambda xs: f"{sum(x['success'] for x in xs)}/{len(xs)}"
            L.append(f"| {cond} | {setup} | {f(gc)} | {f(ng)} | {f(S)} | {f(H)} |")
    if get("noisy", "call"):
        L += ["", "## v9b tests (decided after v9, locked before the v9b run)", ""]
        for cond in ("noisy", "sharded"):
            ca, aa_ = get(cond, "call"), get(cond, "a")
            ks = sorted(set(ca) & set(aa_))
            if not ks:
                continue
            n_, w, l, p = pair(cond, "call", cond, "a")
            tc, ta = st.median(ca[k]["s2_tokens"] for k in ks), st.median(aa_[k]["s2_tokens"] for k in ks)
            ok = (w >= l or p >= 0.05) and tc <= ta / 3
            tag = "**H9b-1**" if cond == "noisy" else "H9b-1 (SHARDED, secondary)"
            L.append(f"- {tag} c-all vs a {cond.upper()}: c-all-only {w}, a-only {l}, p={p:.4f}; median tokens {tc:.0f} vs {ta:.0f} "
                     f"(ratio {tc / ta:.2f}) → {'PASS' if ok else 'not passed'}")
            n_, w, l, p = pair(cond, "call", cond, "aend")
            tag = "**H9b-2**" if cond == "noisy" else "H9b-2 (SHARDED, secondary)"
            L.append(f"- {tag} c-all vs a-end {cond.upper()}: c-all-only {w}, a-end-only {l}, p={p:.4f} → "
                     f"{'PASS' if p < 0.05 and w > l else 'not passed'}")
            cf = get(cond, "cfilt")
            sf, sa2 = sum(cf[k]["success"] for k in ks if k in cf), sum(ca[k]["success"] for k in ks)
            tf = st.median(cf[k]["s2_tokens"] for k in ks if k in cf)
            L.append(f"- H9b-3 ({cond}) c-filter vs c-all: success {sf} vs {sa2}; median tokens {tf:.0f} vs {tc:.0f}")
        # noise lines classified as small_talk / past_story (c-filter, NOISY)
        tot = hit = 0
        for f in glob.glob(os.path.join(OUT, "runs", "noisy", "cfilt", "*.json")):
            lg = json.load(open(f, encoding="utf-8"))
            noise = {t["turn"] for t in lg["transcript"] if t["role"] == "customer" and t.get("noise")}
            for ev in lg["trace"]:
                if ev["kind"] == "note" and ev["turn"] in noise:
                    tot += 1
                    hit += ev["detail"]["msg_kind"] in ("small_talk", "past_story")
            real = [ev for ev in lg["trace"] if ev["kind"] == "note" and ev["turn"] not in noise]
        L.append(f"- side messages dropped by c-filter: {hit}/{tot}")
    if get("noisy", "ball"):
        L += ["", "## v9b addendum: b-all (asked by the owner during the v9b run, locked before it ran)", ""]
        for cond in ("noisy", "sharded"):
            for other in ("b", "a", "call"):
                n_, w, l, p = pair(cond, "ball", cond, other)
                L.append(f"- b-all vs {other} {cond.upper()}: b-all-only {w}, {other}-only {l}, p={p:.4f}")
    if get("noisy", "cready"):
        L += ["", "## v9c tests (decided after v9b, locked before the v9c run)", ""]
        for cond in ("noisy", "sharded"):
            cr, aa_, br_ = get(cond, "cready"), get(cond, "a"), get(cond, "bready")
            ks = sorted(set(cr) & set(aa_) & set(br_))
            if not ks:
                continue
            med = lambda r: st.median(r[k]["s2_tokens"] for k in ks)
            sc = lambda r: sum(r[k]["success"] for k in ks)
            tag = "**H9c-1**" if cond == "noisy" else "H9c-1 (SHARDED, secondary)"
            L.append(f"- {tag} c-ready vs a {cond.upper()}: success {sc(cr)} vs {sc(aa_)}; median tokens {med(cr):.0f} vs {med(aa_):.0f} → "
                     f"{'PASS' if sc(cr) >= sc(aa_) and med(cr) <= med(aa_) / 3 else 'not passed'}")
            n_, w, l, p = pair(cond, "cready", cond, "bready")
            tag = "**H9c-2**" if cond == "noisy" else "H9c-2 (SHARDED, secondary)"
            L.append(f"- {tag} c-ready vs b-ready {cond.upper()}: c-only {w}, b-only {l}, p={p:.4f}; median tokens {med(cr):.0f} vs {med(br_):.0f} → "
                     f"{'PASS' if (w >= l or p >= 0.05) and med(cr) < med(br_) else 'not passed'}")
            for s_ in ("cpready", "aend"):
                o = get(cond, s_)
                if o:
                    L.append(f"- {s_} {cond}: success {sum(o[k]['success'] for k in ks if k in o)}, median tokens "
                             f"{st.median(o[k]['s2_tokens'] for k in ks if k in o):.0f}")
            for s_ in V9C:
                acts = [json.load(open(path(cond, s_, k), encoding="utf-8")).get("n_acts") for k in ks]
                L.append(f"- {s_} {cond}: never acted {sum(1 for x in acts if not x)}/{len(ks)}, mean acts {st.mean(x or 0 for x in acts):.2f}")
    if get("noisy", "cturn"):
        L += ["", "## v9d tests (asked by the owner after v9c, locked before the v9d run)", "",
              "| cond | setup | success | 27B tokens median | final response s (median) | mean wait per message s (median) | model time total s (median) |",
              "|---|---|---|---|---|---|---|"]
        for cond in ("noisy", "sharded"):
            for s_ in ("a", "aturn", "cturn", "aend", "call"):
                o = get(cond, s_)
                if o:
                    v = list(o.values())
                    L.append(f"| {cond} | {s_} | {sum(x['success'] for x in v)} | {st.median(x['s2_tokens'] for x in v):.0f} | "
                             f"{st.median(x['final_s'] for x in v):.1f} | {st.median(x['mean_turn_s'] for x in v):.1f} | "
                             f"{st.median(x['total_s'] for x in v):.1f} |")
        L.append("")
        for cond in ("noisy", "sharded"):
            ct, aa_, at = get(cond, "cturn"), get(cond, "a"), get(cond, "aturn")
            ks = sorted(set(ct) & set(aa_) & set(at))
            if not ks:
                continue
            med = lambda r, f: st.median(r[k][f] for k in ks)
            n_, w, l, p = pair(cond, "cturn", cond, "a")
            ok = (w >= l or p >= 0.05) and med(ct, "s2_tokens") <= med(aa_, "s2_tokens") / 2 and med(ct, "mean_turn_s") <= med(aa_, "mean_turn_s")
            tag = "**H9d-1**" if cond == "noisy" else "H9d-1 (SHARDED, secondary)"
            L.append(f"- {tag} c-turn vs a {cond.upper()}: c-only {w}, a-only {l}, p={p:.4f}; median tokens {med(ct, 's2_tokens'):.0f} vs "
                     f"{med(aa_, 's2_tokens'):.0f}; mean wait {med(ct, 'mean_turn_s'):.1f}s vs {med(aa_, 'mean_turn_s'):.1f}s → {'PASS' if ok else 'not passed'}")
            n_, w, l, p = pair(cond, "cturn", cond, "aturn")
            tag = "**H9d-2**" if cond == "noisy" else "H9d-2 (SHARDED, secondary)"
            L.append(f"- {tag} c-turn vs a-turn {cond.upper()}: c-only {w}, a-turn-only {l}, p={p:.4f} → {'PASS' if p < 0.05 and w > l else 'not passed'}")
            n_, w, l, p = pair(cond, "aturn", cond, "a")
            L.append(f"- a-turn vs a {cond.upper()} (secondary): a-turn-only {w}, a-only {l}, p={p:.4f}")
            sk = [json.load(open(path(cond, "cturn", k), encoding="utf-8")) for k in ks]
            L.append(f"- c-turn {cond}: 27B skipped on {sum(x.get('n_skips') or 0 for x in sk)} of "
                     f"{sum(sum(1 for t in x['transcript'] if t['role'] == 'customer') for x in sk)} messages")

    if get("noisy", "cturn2") or get("noisy", "bturn"):
        L += ["", "## v9e tests (note focuses the 27B at every turn; asked by the owner after v9d, locked before the run)", "",
              "| cond | setup | success | 27B tokens median | action-turn tokens median | final response s | mean wait s | tool calls | failed tool calls | off-goal writes | loop events |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for cond in ("noisy", "sharded"):
            for s_ in ("a", "aturn", "bturn", "cturn2", "cturn3"):
                o = get(cond, s_)
                if o:
                    v = list(o.values())
                    at = [x["act_tokens"] for x in v if x.get("act_tokens") is not None]
                    L.append(f"| {cond} | {s_} | {sum(x['success'] for x in v)}/{len(v)} | {st.median(x['s2_tokens'] for x in v):.0f} | "
                             f"{st.median(at) if at else 0:.0f} | {st.median(x['final_s'] for x in v):.1f} | "
                             f"{st.median(x['mean_turn_s'] for x in v):.1f} | {sum(x['n_tool_calls'] for x in v)} | "
                             f"{sum(x['failed_tools'] for x in v)} | {sum(x['off_goal_actions'] for x in v)} | {sum(x['loop_events'] for x in v)} |")
        L.append("")
        for cond in ("noisy", "sharded"):
            c_, a_, b_ = get(cond, "cturn2"), get(cond, "a"), get(cond, "bturn")
            ks = sorted(set(c_) & set(a_))
            if not ks:
                continue
            med = lambda r, f, kk: st.median(r[k][f] for k in kk)
            sec = "" if cond == "noisy" else " (SHARDED, secondary)"
            n_, w, l, p = pair(cond, "cturn2", cond, "a")
            ok = (w >= l or p >= 0.05) and med(c_, "s2_tokens", ks) < med(a_, "s2_tokens", ks) and med(c_, "mean_turn_s", ks) <= med(a_, "mean_turn_s", ks)
            L.append(f"- **H9e-1**{sec} c-turn2 vs a {cond.upper()}: c-only {w}, a-only {l}, p={p:.4f}; median tokens "
                     f"{med(c_, 's2_tokens', ks):.0f} vs {med(a_, 's2_tokens', ks):.0f}; mean wait {med(c_, 'mean_turn_s', ks):.1f}s vs "
                     f"{med(a_, 'mean_turn_s', ks):.1f}s → {'PASS' if ok else 'not passed'}")
            kb = sorted(set(c_) & set(b_))
            if kb:
                n_, w, l, p = pair(cond, "cturn2", cond, "bturn")
                ok = (w >= l or p >= 0.05) and med(c_, "s2_tokens", kb) < med(b_, "s2_tokens", kb)
                L.append(f"- **H9e-2**{sec} c-turn2 vs b-turn {cond.upper()}: c-only {w}, b-only {l}, p={p:.4f}; median tokens "
                         f"{med(c_, 's2_tokens', kb):.0f} vs {med(b_, 's2_tokens', kb):.0f} → {'PASS' if ok else 'not passed'}")
                n_, w, l, p = pair(cond, "bturn", cond, "a")
                L.append(f"- b-turn vs a {cond.upper()} (secondary): b-only {w}, a-only {l}, p={p:.4f}")
            if get(cond, "aturn"):
                n_, w, l, p = pair(cond, "cturn2", cond, "aturn")
                L.append(f"- c-turn2 vs a-turn {cond.upper()} (secondary, same every-turn form without note/scope): c-only {w}, a-turn-only {l}, p={p:.4f}")
            sc_ = [json.load(open(path(cond, "cturn2", k), encoding="utf-8")).get("scopes") or [] for k in ks]
            flat = [x for y in sc_ for x in y]
            L.append(f"- c-turn2 {cond}: prompt scope per message: " + ", ".join(f"{k} {flat.count(k)}" for k in ("shop", "flight", "all")))
            c3 = get(cond, "cturn3")
            k3 = sorted(set(c3) & set(a_) & set(b_))
            if k3:
                n_, w, l, p = pair(cond, "cturn3", cond, "a")
                ok = (w >= l or p >= 0.05) and med(c3, "s2_tokens", k3) < med(a_, "s2_tokens", k3) and med(c3, "mean_turn_s", k3) <= med(a_, "mean_turn_s", k3)
                L.append(f"- **H9f-1**{sec} c-turn3 vs a {cond.upper()}: c-only {w}, a-only {l}, p={p:.4f}; median tokens {med(c3, 's2_tokens', k3):.0f} vs "
                         f"{med(a_, 's2_tokens', k3):.0f}; mean wait {med(c3, 'mean_turn_s', k3):.1f}s vs {med(a_, 'mean_turn_s', k3):.1f}s → {'PASS' if ok else 'not passed'}")
                n_, w, l, p = pair(cond, "cturn3", cond, "bturn")
                ok = (w >= l or p >= 0.05) and med(c3, "s2_tokens", k3) < med(b_, "s2_tokens", k3)
                L.append(f"- **H9f-2**{sec} c-turn3 vs b-turn {cond.upper()}: c-only {w}, b-only {l}, p={p:.4f}; median tokens {med(c3, 's2_tokens', k3):.0f} vs {med(b_, 's2_tokens', k3):.0f} → {'PASS' if ok else 'not passed'}")
                n_, w, l, p = pair(cond, "cturn3", cond, "cturn2")
                hid = sum(json.load(open(path(cond, "cturn3", k), encoding="utf-8")).get("n_hidden") or 0 for k in k3)
                L.append(f"- c-turn3 vs c-turn2 {cond.upper()} (secondary): c3-only {w}, c2-only {l}, p={p:.4f}; goal hidden on {hid} messages")

    # rule-based examples (NOISY)
    cp, aa = get("noisy", "cplus"), get("noisy", "a")
    ks = sorted(set(cp) & set(aa), key=lambda i: (i[0] != "S", int(i[1:])))
    ex1 = next((k for k in ks if cp[k]["success"] and not aa[k]["success"]), None)
    both = [k for k in ks if cp[k]["success"] and aa[k]["success"]]
    ex2 = max(both, key=lambda k: aa[k]["s2_tokens"] - cp[k]["s2_tokens"]) if both else None
    ex3 = next((k for k in ks if aa[k]["success"] and not cp[k]["success"]), None)
    L += ["", "## Examples (rule in PREREG_v9)", "",
          f"1. a fails, c+ succeeds: {ex1}", f"2. both succeed, largest token gap: {ex2}"
          + (f" (a {aa[ex2]['s2_tokens']} vs c+ {cp[ex2]['s2_tokens']})" if ex2 else ""),
          f"3. a succeeds, c+ fails: {ex3}"]
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    with open(os.path.join(OUT, "metrics.jsonl"), "w", encoding="utf-8") as f:
        for (cond, setup, sid), m in sorted(rows.items()):
            f.write(json.dumps(dict(m, cond=cond, v9_setup=setup), ensure_ascii=False) + "\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--ids", nargs="+")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--summary-only", action="store_true")
    ap.add_argument("--v9d", action="store_true", help="run only the v9d every-turn bots (aturn, cturn)")
    ap.add_argument("--v9f", action="store_true", help="run only c-turn3 (v9f)")
    ap.add_argument("--v9e", action="store_true", help="run only the v9e focus bots (bturn, cturn2)")
    ap.add_argument("--v9c", action="store_true", help="run only the v9c gate bots")
    ap.add_argument("--ball", action="store_true", help="run only b-all (v9b addendum)")
    ap.add_argument("--v9b", action="store_true", help="run only the v9b bots (call, cfilt, aend)")
    a = ap.parse_args()
    if a.summary_only:
        return summarize()
    scs, shards = load_all()
    ids = [i for i in sorted(shards, key=lambda i: (i[0] != "S", int(i[1:]))) if i in scs]
    if a.ids:
        ids = [i for i in ids if i in set(a.ids)]
    if a.limit:
        ids = ids[:a.limit]
    cfg, th = load_config()
    clients = make_clients(cfg, mock=a.mock)
    lp = lp_client(cfg, a.mock)
    todo = [j for j in jobs(ids, a.v9b, a.ball, a.v9c, a.v9d, a.v9e, a.v9f) if not os.path.exists(path(j[1], j[2], j[0]))]
    print(f"{len(ids)} stories, {len(todo)} conversations to run", flush=True)
    done = [0]

    def work(j):
        sid, cond, setup = j
        sc = scs[sid]
        log = run_one(sc, make_turns(sc, shards[sid]["turns"], cond), cond, setup, clients, cfg, th, lp)
        p = path(cond, setup, sid)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(log, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        done[0] += 1
        if done[0] % 20 == 0 or done[0] == len(todo):
            print(f"v9 {done[0]} / {len(todo)}", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, todo))
    summarize()


if __name__ == "__main__":
    main()
