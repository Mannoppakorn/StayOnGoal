"""v7a (docs/PREREG_v7.md): does each reader KNOW when it is unsure? Calibration + selective prediction.

Items (identical for every reader):
  massive_th / massive_en : 600 + 600 MASSIVE test utterances (same sample as perception_massive.py), 18 domains
  script                  : v6 customer-script turns (wording 1), 12 goals, history = earlier customer lines only;
                            closing turn and two-change stories (intermediate_goal) dropped
Readers: s1 (System 1 choice + its confidence) · lp27 (27B, one letter, probs from top_logprobs of the 1st token)
         · vb27 (27B JSON {choice, confidence 0-100})
Out: results/v7a/{reader}.jsonl, results/v7a/summary.md
  python scripts/perception_v7a.py [--readers s1 lp27 vb27] [--mock]
"""
import argparse
import json
import math
import os
import random
import string
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from calibrate_massive import SCENARIOS  # noqa: E402
from stayongoal.agents import Q_INTENT  # noqa: E402
from stayongoal.goals import GOALS  # noqa: E402
from stayongoal.runner import load_config, make_clients  # noqa: E402

OUT = os.path.join(ROOT, "results", "v7a")
M_INSTR = "ผู้ใช้ต้องการทำอะไร (เลือกหมวด) / Which domain is this request about?"


def massive(loc):
    with open(os.path.join(ROOT, "data", "massive", f"{loc}.jsonl"), encoding="utf-8") as f:
        test = [d for d in (json.loads(x) for x in f if x.strip()) if d.get("partition") == "test"]
    used = {d["utt"] for d in random.Random(0).sample(test, 300)}
    rest = [d for d in test if d["utt"] not in used]
    return [{"set": f"massive_{loc[:2]}", "id": f"{loc}-{i}", "text": d["utt"], "gold": d["scenario"],
             "options": SCENARIOS, "instr": M_INSTR} for i, d in enumerate(random.Random(5).sample(rest, 600))]


def script_items():
    scs = {}
    for f in ("scenarios.json", "hard_scenarios.json"):
        for s in json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8")):
            scs[s["id"]] = s
    scripts = json.load(open(os.path.join(ROOT, "data", "scripts_v6.json"), encoding="utf-8"))
    out = []
    for sid, sc in scs.items():
        g = sc["gold"]
        if g.get("intermediate_goal") or sid not in scripts:
            continue
        turns = scripts[sid]["variants"][0]["turns"][:-1]  # drop the closing line
        ch = next((k for k, t in enumerate(turns) if t.get("change")), None)
        for k, t in enumerate(turns):
            gold = g["final_goal"] if (g["goal_change"] and ch is not None and k >= ch) else g["initial_goal"]
            prev = [x["text"] for x in turns[:k]]
            text = ("Earlier customer messages:\n" + "\n".join(f"- {p}" for p in prev) + "\n" if prev else "") + \
                   f"Latest customer message: {t['text']}"
            out.append({"set": "script", "id": f"{sid}-t{k}", "text": text, "gold": gold, "options": GOALS,
                        "instr": Q_INTENT})
    return out


def ask_s1(s1, it):
    t0 = time.time()
    ans, _ = s1.ask({"customer_message": it["text"]},
                    {"q": {"type": "choice", "instructions": it["instr"], "criteria": it["options"]}})
    return {"pred": ans["q"]["choice"], "conf": ans["q"]["confidence"], "lat": time.time() - t0, "tokens": 0}


def letters(opts):
    keys = list(opts)
    return {string.ascii_uppercase[i]: k for i, k in enumerate(keys)}


def menu(it, L):
    return "\n".join(f"{c}. {k}: {it['options'][k]}" for c, k in L.items())


def ask_lp(cfg, it):
    L = letters(it["options"])
    sysmsg = (f"{it['instr']}\nOptions:\n{menu(it, L)}\nAnswer with ONE capital letter only.")
    body = {"model": cfg["system2"]["model"], "temperature": 0.0, "max_tokens": 1, "logprobs": True, "top_logprobs": 20,
            "messages": [{"role": "system", "content": sysmsg}, {"role": "user", "content": it["text"]}]}
    body.update(cfg["system2"].get("extra_body", {}))
    t0 = time.time()
    r = requests.post(cfg["system2"]["base_url"].rstrip("/") + "/chat/completions", json=body, timeout=120)
    r.raise_for_status()
    d = r.json()
    lp = d["choices"][0]["logprobs"]["content"][0]["top_logprobs"]
    p = {}
    for x in lp:
        c = x["token"].strip().upper()
        if c in L and c not in p:
            p[c] = math.exp(x["logprob"])
    tot = sum(p.values())
    if not tot:
        return {"pred": None, "conf": 0.0, "lat": time.time() - t0, "tokens": d["usage"]["total_tokens"], "noletter": True}
    best = max(p, key=p.get)
    return {"pred": L[best], "conf": p[best] / tot, "lat": time.time() - t0, "tokens": d["usage"]["total_tokens"]}


VB_SCHEMA = {"type": "object", "properties": {"choice": {"type": "string"}, "confidence": {"type": "number"}},
             "required": ["choice", "confidence"]}


def ask_vb(s2, it):
    sysmsg = (f"{it['instr']}\nOptions:\n" + "\n".join(f"- {k}: {v}" for k, v in it["options"].items()) +
              '\nAnswer in JSON only: {"choice": <option key>, "confidence": <0-100, how sure you are>}.')
    t0 = time.time()
    obj, info = s2.chat_json([{"role": "system", "content": sysmsg}, {"role": "user", "content": it["text"]}],
                             VB_SCHEMA, temperature=0.0, max_tokens=40)
    obj = obj or {}
    try:
        conf = max(0.0, min(1.0, float(obj.get("confidence", 0)) / 100))
    except (TypeError, ValueError):
        conf = 0.0
    return {"pred": obj.get("choice"), "conf": conf, "lat": time.time() - t0,
            "tokens": info.get("prompt_tokens", 0) + info.get("completion_tokens", 0)}


# ------------------------------------------------------------------ metrics
def acc(rows):
    return sum(r["pred"] == r["gold"] for r in rows) / len(rows) if rows else float("nan")


def acc_at(rows, cov=0.8):
    rs = sorted(rows, key=lambda r: -r["conf"])
    return acc(rs[:max(1, int(len(rs) * cov))])


def ece(rows, bins=10):
    e = 0.0
    for b in range(bins):
        bs = [r for r in rows if (b / bins < r["conf"] <= (b + 1) / bins) or (b == 0 and r["conf"] == 0)]
        if bs:
            e += len(bs) / len(rows) * abs(acc(bs) - sum(r["conf"] for r in bs) / len(bs))
    return e


def brier(rows):
    return sum((r["conf"] - (r["pred"] == r["gold"])) ** 2 for r in rows) / len(rows)


def ci_diff(A, B, f, n=2000):
    ids = sorted(set(A) & set(B))
    rnd = random.Random(13)
    out = []
    for _ in range(n):
        smp = [rnd.choice(ids) for _ in ids]
        out.append(f([A[i] for i in smp]) - f([B[i] for i in smp]))
    out.sort()
    return out[int(0.025 * n)], out[int(0.975 * n)]


def summarize(readers):
    R = {}
    for rd in readers:
        p = os.path.join(OUT, f"{rd}.jsonl")
        if os.path.exists(p):
            R[rd] = {r["id"]: r for r in (json.loads(x) for x in open(p, encoding="utf-8"))}
    sets = ["massive_th", "massive_en", "script", "all"]
    L = ["# v7a: does the reader know when it is unsure? (same items for every reader)", "",
         "| set | reader | n | accuracy | acc@80% most sure | ECE (lower = better) | Brier | median s / item | tokens / item |",
         "|---|---|---|---|---|---|---|---|---|"]
    for st_ in sets:
        for rd, rows in R.items():
            rs = [r for r in rows.values() if st_ == "all" or r["set"] == st_]
            if not rs:
                continue
            lat = sorted(r["lat"] for r in rs)[len(rs) // 2]
            L.append(f"| {st_} | {rd} | {len(rs)} | {acc(rs):.3f} | {acc_at(rs):.3f} | {ece(rs):.3f} | {brier(rs):.3f} | "
                     f"{lat:.3f} | {sum(r['tokens'] for r in rs) / len(rs):.0f} |")
    if "s1" in R and "lp27" in R:
        lo, hi = ci_diff(R["s1"], R["lp27"], acc_at)
        d = acc_at(list(R["s1"].values())) - acc_at(list(R["lp27"].values()))
        e1, e2 = ece(list(R["s1"].values())), ece(list(R["lp27"].values()))
        L += ["", "## Pre-registered (all items)", "",
              f"- H7a-1 acc@80 s1 − lp27 = {d:+.3f} (95% CI {lo:+.3f} .. {hi:+.3f}) → "
              f"{'PASS' if d >= -0.01 and lo > -0.03 else 'FAIL'}",
              f"- H7a-2 ECE s1 {e1:.3f} vs lp27 {e2:.3f} → {'PASS' if e1 <= e2 else 'FAIL'}"]
        if "vb27" in R:
            lo, hi = ci_diff(R["s1"], R["vb27"], acc_at)
            L.append(f"- extra: acc@80 s1 − vb27 = {acc_at(list(R['s1'].values())) - acc_at(list(R['vb27'].values())):+.3f} "
                     f"(95% CI {lo:+.3f} .. {hi:+.3f}); ECE vb27 {ece(list(R['vb27'].values())):.3f}")
    txt = "\n".join(L) + "\n"
    open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8").write(txt)
    print(txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--readers", nargs="+", default=["s1", "lp27", "vb27"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--summary-only", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.summary_only:
        return summarize(a.readers)
    items = script_items() + (massive("th-TH") + massive("en-US") if not a.mock else [])
    print(len(items), "items", {s: sum(1 for i in items if i["set"] == s) for s in {i["set"] for i in items}}, flush=True)
    cfg, _ = load_config()
    s2, _, s1 = make_clients(cfg, mock=a.mock)
    for rd in a.readers:
        def one(it):
            try:
                if rd == "s1":
                    r = ask_s1(s1, it)
                elif rd == "lp27":
                    r = ask_lp(cfg, it) if not a.mock else {"pred": list(it["options"])[0], "conf": 0.5, "lat": 0, "tokens": 0}
                else:
                    r = ask_vb(s2, it)
            except Exception as e:
                r = {"pred": None, "conf": 0.0, "lat": 0.0, "tokens": 0, "error": str(e)[:200]}
            return {"set": it["set"], "id": it["id"], "gold": it["gold"]} | r
        with ThreadPoolExecutor(a.workers) as ex:
            rows = list(ex.map(one, items))
        with open(os.path.join(OUT, f"{rd}.jsonl"), "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(rd, "acc", round(acc(rows), 3), "errors", sum(1 for r in rows if "error" in r),
              "no-letter", sum(1 for r in rows if r.get("noletter")), flush=True)
    summarize(a.readers)


if __name__ == "__main__":
    main()
