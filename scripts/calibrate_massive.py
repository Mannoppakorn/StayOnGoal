"""Phase 3: calibrate System 1 on MASSIVE (Thai th-TH + English en-US) and set tau_act.

Why: System 1 returns a confidence for every decision. Before the main experiment we check, on data that
is NOT part of the 50 test conversations, whether "confidence = 0.8" really means ~80% correct, and pick
the act threshold tau_act = the lowest confidence at which System 1 is right >= TARGET of the time.
The 50 test conversations are never used for tuning.

Task: MASSIVE "scenario" classification (18 domains; fits the <=26-option limit of the Ollama build).
Data: official MASSIVE 1.1 release (Amazon, CC BY 4.0), test partition.

  python scripts/calibrate_massive.py --n 300            # 300 utterances per language
  python scripts/calibrate_massive.py --mock --n 20      # pipeline check
"""
import argparse
import io
import json
import os
import random
import sys
import tarfile

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from stayongoal.runner import ROOT, load_config  # noqa: E402
from stayongoal.system1 import MockSystem1, System1Client  # noqa: E402

URL = "https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz"
LOCALES = ["th-TH", "en-US"]
SCENARIOS = {
    "alarm": "ตั้ง/ลบนาฬิกาปลุก (alarms)", "audio": "ระดับเสียง/ปิดเสียง (volume, mute)",
    "calendar": "นัดหมาย/ปฏิทิน/เตือนความจำ (calendar, reminders)", "cooking": "ทำอาหาร/สูตรอาหาร (cooking, recipes)",
    "datetime": "วันที่/เวลา/เขตเวลา (date and time)", "email": "อีเมล (email)",
    "general": "คุยทั่วไป/มุก/ยืนยัน (general chit-chat)", "iot": "อุปกรณ์บ้านอัจฉริยะ ไฟ/ปลั๊ก/เครื่องดูดฝุ่น (smart home)",
    "lists": "รายการ/ลิสต์ (lists)", "music": "ข้อมูลเพลง/ชอบเพลง (music settings, likes)",
    "news": "ข่าว (news)", "play": "เล่นเพลง/พอดแคสต์/วิทยุ/เกม (play media)",
    "qa": "ถามความรู้/นิยาม/คำนวณ/สกุลเงิน (questions, facts)", "recommendation": "แนะนำร้าน/สถานที่/หนัง (recommendations)",
    "social": "โซเชียลมีเดีย/ร้องเรียนบริษัท (social media)", "takeaway": "สั่งอาหาร/เดลิเวอรี (takeaway)",
    "transport": "เดินทาง/ตั๋ว/แท็กซี่/รถไฟ (transport)", "weather": "สภาพอากาศ (weather)",
}
TARGET = 0.90


def load_massive(cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    data = {}
    missing = [loc for loc in LOCALES if not os.path.exists(os.path.join(cache_dir, f"{loc}.jsonl"))]
    if missing:
        print("downloading MASSIVE 1.1 ...")
        r = requests.get(URL, timeout=600)
        r.raise_for_status()
        with tarfile.open(fileobj=io.BytesIO(r.content), mode="r:gz") as tar:
            for m in tar.getmembers():
                base = os.path.basename(m.name)
                if base in {f"{loc}.jsonl" for loc in LOCALES}:
                    with open(os.path.join(cache_dir, base), "wb") as f:
                        f.write(tar.extractfile(m).read())
    for loc in LOCALES:
        with open(os.path.join(cache_dir, f"{loc}.jsonl"), encoding="utf-8") as f:
            data[loc] = [d for d in (json.loads(line) for line in f if line.strip()) if d.get("partition") == "test"]
    return data


def ece(rows, bins=10):
    total, err, table = len(rows), 0.0, []
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        sel = [r for r in rows if (lo < r["conf"] <= hi) or (b == 0 and r["conf"] == 0)]
        if not sel:
            continue
        acc = sum(r["correct"] for r in sel) / len(sel)
        conf = sum(r["conf"] for r in sel) / len(sel)
        err += len(sel) / total * abs(acc - conf)
        table.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": len(sel), "accuracy": round(acc, 3),
                      "mean_conf": round(conf, 3)})
    return err, table


def pick_threshold(rows):
    for t in [x / 100 for x in range(30, 100, 5)]:
        sel = [r for r in rows if r["conf"] >= t]
        if len(sel) >= 10 and sum(r["correct"] for r in sel) / len(sel) >= TARGET:
            return t, len(sel) / len(rows), sum(r["correct"] for r in sel) / len(sel)
    return 0.9, None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300, help="utterances per language")
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    cfg, th = load_config()
    out_dir = os.path.join(ROOT, "results", "calibration")
    os.makedirs(out_dir, exist_ok=True)
    s1 = MockSystem1() if a.mock else System1Client(cfg["system1"]["base_url"], cfg["system1"]["model"])
    if a.mock:
        data = {loc: [{"utt": "wake me up at 7", "scenario": "alarm", "partition": "test"}] * a.n
                for loc in LOCALES}
    else:
        data = load_massive(os.path.join(ROOT, "data", "massive"))
    rows = []
    for loc in LOCALES:
        items = random.Random(0).sample(data[loc], min(a.n, len(data[loc])))
        for i, d in enumerate(items):
            ans, info = s1.ask({"customer_message": d["utt"]},
                               {"domain": {"type": "choice", "instructions":
                                           "ผู้ใช้ต้องการทำอะไร (เลือกหมวด) / Which domain is this request about?",
                                           "criteria": SCENARIOS}})
            a1 = ans["domain"]
            rows.append({"locale": loc, "utt": d["utt"], "gold": d["scenario"], "pred": a1["choice"],
                         "conf": float(a1["confidence"]), "correct": int(a1["choice"] == d["scenario"]),
                         "latency_s": info["latency_s"]})
            if (i + 1) % 50 == 0:
                print(f"{loc}: {i + 1}/{len(items)}", flush=True)
    report = {"target_accuracy": TARGET, "n_per_locale": a.n, "by_locale": {}}
    for loc in LOCALES + ["all"]:
        sel = rows if loc == "all" else [r for r in rows if r["locale"] == loc]
        e, table = ece(sel)
        t, cov, acc_at = pick_threshold(sel)
        lat = sorted(r["latency_s"] for r in sel)
        report["by_locale"][loc] = {
            "n": len(sel), "accuracy": round(sum(r["correct"] for r in sel) / len(sel), 4), "ece": round(e, 4),
            "threshold_for_target": t, "coverage_at_threshold": cov, "accuracy_at_threshold": acc_at,
            "latency_ms_median": round(1000 * lat[len(lat) // 2], 1),
            "latency_ms_p90": round(1000 * lat[int(len(lat) * 0.9) - 1], 1), "reliability": table}
    tau = report["by_locale"]["all"]["threshold_for_target"]
    th.update({"tau_act": tau, "source": f"calibrate_massive.py: lowest confidence with >= {TARGET:.0%} "
                                         f"accuracy on MASSIVE th-TH+en-US test (n={len(rows)})"})
    with open(os.path.join(ROOT, cfg["thresholds_file"]), "w", encoding="utf-8") as f:
        json.dump(th, f, indent=2)
    with open(os.path.join(out_dir, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "predictions.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    try:  # reliability diagram
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(3.6, 3.4), dpi=200)
        ax.plot([0, 1], [0, 1], "--", color="#999", lw=1, label="perfect calibration")
        for loc, c in [("th-TH", "#0f8a7e"), ("en-US", "#5b54c9")]:
            tb = report["by_locale"][loc]["reliability"]
            ax.plot([x["mean_conf"] for x in tb], [x["accuracy"] for x in tb], "o-", color=c, ms=3,
                    label=f"{loc} (ECE {report['by_locale'][loc]['ece']:.3f})")
        ax.axvline(tau, color="#c26a12", lw=1, label=f"tau_act = {tau}")
        ax.set_xlabel("System 1 confidence", fontsize=8)
        ax.set_ylabel("accuracy", fontsize=8)
        ax.legend(fontsize=6, frameon=False)
        fig.tight_layout()
        fig.savefig(os.path.join(out_dir, "reliability.png"))
    except Exception as e:
        print("plot skipped:", e)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "reliability"}
                      for k, v in report["by_locale"].items()}, indent=2))
    print(f"\ntau_act set to {tau} in {cfg['thresholds_file']}")


if __name__ == "__main__":
    main()
