"""v4-M (docs/PREREG_v4.md, addendum): perception on real Thai user utterances from MASSIVE 1.1 th-TH.

Task: which of the 18 MASSIVE scenarios is the request about (same task and option text as calibrate_massive.py).
Items: 600 th-TH test utterances NOT in the 300 used for calibration (random.Random(0) sample), drawn with seed 5.
Arms: s1 (System 1 choice), b27 (27B, JSON enum), b8 (8B, same prompt). Latency: 60 items one at a time.
Out : results/perception_massive/{arm}.jsonl, latency.json, summary.md
"""
import json
import os
import random
import statistics as st
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from calibrate_massive import SCENARIOS  # noqa: E402
from stayongoal.llm import LLMClient  # noqa: E402
from stayongoal.runner import load_config, make_clients  # noqa: E402

import argparse  # noqa: E402
AP = argparse.ArgumentParser()
AP.add_argument("--locale", default="th-TH", choices=["th-TH", "en-US"])
AP.add_argument("--arms", nargs="+", default=["s1", "b27", "b8"])
ARGS = AP.parse_args()
OUT = os.path.join(ROOT, "results", "perception_massive" + ("" if ARGS.locale == "th-TH" else "_en"))
INSTR = "ผู้ใช้ต้องการทำอะไร (เลือกหมวด) / Which domain is this request about?"
SCHEMA = {"type": "object", "properties": {"domain": {"type": "string", "enum": list(SCENARIOS)}}, "required": ["domain"]}
SYS = ("Classify the user's request into exactly one domain. Answer in JSON only.\n" + INSTR + "\nDomains:\n" +
       "\n".join(f"- {k}: {v}" for k, v in SCENARIOS.items()))


def items():
    with open(os.path.join(ROOT, "data", "massive", f"{ARGS.locale}.jsonl"), encoding="utf-8") as f:
        test = [d for d in (json.loads(x) for x in f if x.strip()) if d.get("partition") == "test"]
    used = {d["utt"] for d in random.Random(0).sample(test, 300)}  # calibration sample (calibrate_massive.py)
    rest = [d for d in test if d["utt"] not in used]
    return random.Random(5).sample(rest, 600)


def ask(arm, clients, d):
    s1, llm = clients
    t0 = time.time()
    if arm == "s1":
        ans, _ = s1.ask({"customer_message": d["utt"]}, {"domain": {"type": "choice", "instructions": INSTR,
                                                                    "criteria": SCENARIOS}})
        return {"pred": ans["domain"]["choice"], "conf": ans["domain"]["confidence"], "lat": time.time() - t0, "tokens": 0}
    obj, info = llm.chat_json([{"role": "system", "content": SYS}, {"role": "user", "content": d["utt"]}], SCHEMA,
                              temperature=0.0, max_tokens=30)
    return {"pred": (obj or {}).get("domain"), "lat": time.time() - t0,
            "tokens": info.get("prompt_tokens", 0) + info.get("completion_tokens", 0)}


def main():
    os.makedirs(OUT, exist_ok=True)
    cfg, th = load_config()
    s2, _, s1 = make_clients(cfg)
    llms = {"s1": (s1, None), "b27": (s1, s2),
            "b8": (s1, LLMClient("http://127.0.0.1:18032/v1", "qwen3-8b", "EMPTY", extra_body=cfg["system2"].get("extra_body")))}
    llms = {k: v for k, v in llms.items() if k in ARGS.arms}  # v6: 8B runs later, alone on the GPU
    data = items()
    print(len(data), "items", flush=True)
    for arm, cl in llms.items():
        def one(d):
            try:
                r = ask(arm, cl, d)
            except Exception as e:
                r = {"error": str(e)[:200], "pred": None}
            return {"utt": d["utt"], "gold": d["scenario"]} | r
        with ThreadPoolExecutor(8) as ex:
            rows = list(ex.map(one, data))
        with open(os.path.join(OUT, f"{arm}.jsonl"), "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(arm, "acc", round(sum(r["pred"] == r["gold"] for r in rows) / len(rows), 3),
              "errors", sum(1 for r in rows if "error" in r), flush=True)
    lat = {}
    sample = random.Random(7).sample(data, 60)
    for arm, cl in llms.items():
        ask(arm, cl, sample[0])
        ls = [ask(arm, cl, d)["lat"] for d in sample]
        lat[arm] = {"median_s": st.median(ls), "p90_s": sorted(ls)[54], "n": 60}
        print(arm, lat[arm], flush=True)
    lp = os.path.join(OUT, "latency.json")
    lat = (json.load(open(lp)) if os.path.exists(lp) else {}) | lat
    json.dump(lat, open(lp, "w"), indent=2)
    L = [f"# MASSIVE {ARGS.locale} perception (600 real utterances, 18 domains)", "",
         "| arm | accuracy | median latency s | p90 s | LLM tokens / item | errors |", "|---|---|---|---|---|---|"]
    names = {"s1": "(c) System 1 0.8B", "b27": "(b) LLM 27B", "b8": "(b) LLM 8B"}
    for arm in [x for x in ("s1", "b27", "b8") if os.path.exists(os.path.join(OUT, f"{x}.jsonl"))]:
        rows = [json.loads(x) for x in open(os.path.join(OUT, f"{arm}.jsonl"), encoding="utf-8")]
        accv = sum(r["pred"] == r["gold"] for r in rows) / len(rows)
        tok = sum(r.get("tokens", 0) for r in rows) / len(rows)
        L.append(f"| {names[arm]} | {accv:.3f} | {lat[arm]['median_s']:.3f} | {lat[arm]['p90_s']:.3f} | {tok:.0f} | "
                 f"{sum(1 for r in rows if 'error' in r)} |")
    open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
