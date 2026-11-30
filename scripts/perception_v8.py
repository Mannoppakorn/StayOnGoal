"""v8 (docs/PREREG_v8.md): System 1 + 27B router on NEW data (MASSIVE dev + script wordings 2-3).

  python scripts/perception_v8.py            # run s1 + lp27 sequentially, then summary
  python scripts/perception_v8.py --summary-only
Out: results/v8/{s1,lp27}.jsonl, results/v8/summary.md
"""
import argparse
import json
import os
import random
import sys
from math import comb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import perception_v7a as v7  # noqa: E402
from calibrate_massive import SCENARIOS  # noqa: E402
from stayongoal.agents import Q_INTENT  # noqa: E402
from stayongoal.goals import GOALS  # noqa: E402
from stayongoal.runner import load_config, make_clients  # noqa: E402

OUT = os.path.join(ROOT, "results", "v8")
TAU = 0.7  # fixed by PREREG_v8 (= tau_act)


def massive_dev(loc):
    with open(os.path.join(ROOT, "data", "massive", f"{loc}.jsonl"), encoding="utf-8") as f:
        rows = [json.loads(x) for x in f if x.strip()]
    dev = [d for d in rows if d.get("partition") in ("dev", "validation")]
    assert len(dev) >= 600, (loc, len(dev), sorted({d.get("partition") for d in rows}))
    return [{"set": f"dev_{loc[:2]}", "id": f"dev-{loc}-{i}", "text": d["utt"], "gold": d["scenario"],
             "options": SCENARIOS, "instr": v7.M_INSTR} for i, d in enumerate(random.Random(8).sample(dev, 600))]


def script_items():
    scs = {}
    for f in ("scenarios.json", "hard_scenarios.json"):
        for s in json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8")):
            scs[s["id"]] = s
    scripts = json.load(open(os.path.join(ROOT, "data", "scripts_v6.json"), encoding="utf-8"))
    out = []
    for w in (2, 3):
        for sid, sc in scs.items():
            g = sc["gold"]
            if g.get("intermediate_goal") or sid not in scripts:
                continue
            turns = scripts[sid]["variants"][w - 1]["turns"][:-1]
            ch = next((k for k, t in enumerate(turns) if t.get("change")), None)
            for k, t in enumerate(turns):
                gold = g["final_goal"] if (g["goal_change"] and ch is not None and k >= ch) else g["initial_goal"]
                prev = [x["text"] for x in turns[:k]]
                text = ("Earlier customer messages:\n" + "\n".join(f"- {p}" for p in prev) + "\n" if prev else "") + \
                       f"Latest customer message: {t['text']}"
                out.append({"set": "script_w23", "id": f"{sid}-w{w}-t{k}", "text": text, "gold": gold,
                            "options": GOALS, "instr": Q_INTENT})
    return out


def mcnemar(w, l):
    n = w + l
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n) if n else 1.0


def summarize():
    R = {rd: {r["id"]: r for r in map(json.loads, open(os.path.join(OUT, f"{rd}.jsonl"), encoding="utf-8"))}
         for rd in ("s1", "lp27")}
    ids = [i for i in R["s1"] if i in R["lp27"]]
    ok = lambda r: r["pred"] == r["gold"]  # noqa: E731
    rout = {i: (R["lp27"][i] if R["s1"][i]["conf"] < TAU else R["s1"][i]) for i in ids}
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else float("nan")  # noqa: E731
    L = [f"# v8: System 1 + 27B router (tau = {TAU}) on new data", "",
         "| set | n | S1 alone | 27B alone | router | sent to 27B | router vs 27B (win/lose, p) | router vs S1 (win/lose, p) "
         "| median s: S1 / 27B / router | 27B tokens / item: 27B alone / router |", "|---|---|---|---|---|---|---|---|---|---|"]
    res = {}
    for st in ("dev_th", "dev_en", "dev_all", "script_w23"):
        ks = [i for i in ids if (R["s1"][i]["set"] == st or (st == "dev_all" and R["s1"][i]["set"].startswith("dev_")))]
        if not ks:
            continue
        a1, a2, ar = (sum(ok(X[k]) for k in ks) for X in (R["s1"], R["lp27"], rout))
        sent = sum(R["s1"][k]["conf"] < TAU for k in ks)
        w2 = sum(ok(rout[k]) and not ok(R["lp27"][k]) for k in ks); l2 = sum(not ok(rout[k]) and ok(R["lp27"][k]) for k in ks)
        w1 = sum(ok(rout[k]) and not ok(R["s1"][k]) for k in ks); l1 = sum(not ok(rout[k]) and ok(R["s1"][k]) for k in ks)
        lat_r = [R["s1"][k]["lat"] + (R["lp27"][k]["lat"] if R["s1"][k]["conf"] < TAU else 0) for k in ks]
        tok2 = sum(R["lp27"][k]["tokens"] for k in ks) / len(ks)
        tokr = sum(R["lp27"][k]["tokens"] for k in ks if R["s1"][k]["conf"] < TAU) / len(ks)
        res[st] = dict(n=len(ks), a1=a1, a2=a2, ar=ar, sent=sent, p2=mcnemar(w2, l2))
        L.append(f"| {st} | {len(ks)} | {a1} ({a1/len(ks):.3f}) | {a2} ({a2/len(ks):.3f}) | **{ar} ({ar/len(ks):.3f})** | "
                 f"{sent} ({sent/len(ks):.0%}) | {w2}/{l2}, p={mcnemar(w2, l2):.4f} | {w1}/{l1}, p={mcnemar(w1, l1):.4f} | "
                 f"{med([R['s1'][k]['lat'] for k in ks]):.2f} / {med([R['lp27'][k]['lat'] for k in ks]):.2f} / {med(lat_r):.2f} | "
                 f"{tok2:.0f} / {tokr:.0f} |")
    d = res.get("dev_all")
    if d:
        h1 = d["ar"] > d["a2"] and d["p2"] < 0.05 and all(res[s]["ar"] >= res[s]["a2"] for s in ("dev_th", "dev_en"))
        L += ["", "## Pre-registered", "",
              f"- H8-1 router > 27B on MASSIVE dev (pooled p < 0.05, ≥ in each language): {d['ar']} vs {d['a2']}, "
              f"p = {d['p2']:.4f} → **{'PASS' if h1 else 'FAIL'}**",
              f"- H8-2 sent to 27B ≤ 25 %: {d['sent']/d['n']:.1%} → **{'PASS' if d['sent']/d['n'] <= 0.25 else 'FAIL'}**"]
    txt = "\n".join(L) + "\n"
    open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8").write(txt)
    print(txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary-only", action="store_true")
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.summary_only:
        return summarize()
    items = script_items() + ([] if a.mock else massive_dev("th-TH") + massive_dev("en-US"))
    print(len(items), "items", {s: sum(1 for i in items if i["set"] == s) for s in {i["set"] for i in items}}, flush=True)
    cfg, _ = load_config()
    s2, _, s1 = make_clients(cfg, mock=a.mock)
    for rd in ("s1", "lp27"):
        path = os.path.join(OUT, f"{rd}.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            for n, it in enumerate(items, 1):
                try:
                    r = v7.ask_s1(s1, it) if rd == "s1" else v7.ask_lp(cfg, it)
                except Exception as e:
                    r = {"pred": None, "conf": 0.0, "lat": 0.0, "tokens": 0, "error": str(e)[:200]}
                f.write(json.dumps({"set": it["set"], "id": it["id"], "gold": it["gold"]} | r, ensure_ascii=False) + "\n")
                if n % 100 == 0:
                    print(rd, n, "/", len(items), flush=True)
        print(rd, "done", flush=True)
    summarize()


if __name__ == "__main__":
    main()
