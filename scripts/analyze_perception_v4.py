"""Score the v4 perception test (docs/PREREG_v4.md). Writes results/perception_v4/summary.md."""
import csv
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "results", "perception_v4")
ARMS = [("s1", "(c) System 1 0.8B"), ("b27", "(b) LLM check 27B"), ("b8", "(b) LLM check 8B")]


def load(arm):
    with open(os.path.join(D, f"{arm}.jsonl"), encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def intent_rows(rows):
    return [r for r in rows if r["gold_intent"] and "error" not in r]


def change_rows(rows):
    return [r for r in rows if r["gold_change"] is not None and not r["two"] and "error" not in r]


def pred_change(r, arm, mode):
    if arm == "s1" or mode == "label":
        return bool(r["label_change"])
    return bool(r["said_change"])


def acc(rows):
    return sum(r["intent"] == r["gold_intent"] for r in rows) / len(rows) if rows else None


def prf(rows, arm, mode):
    tp = sum(1 for r in rows if r["gold_change"] and pred_change(r, arm, mode))
    fp = sum(1 for r in rows if not r["gold_change"] and pred_change(r, arm, mode))
    fn = sum(1 for r in rows if r["gold_change"] and not pred_change(r, arm, mode))
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    return p, rc, (2 * p * rc / (p + rc) if p + rc else 0.0)


def boot_diff(fa, fb, convs, n=2000):
    random.seed(11)
    out = []
    for _ in range(n):
        s = [random.choice(convs) for _ in convs]
        out.append(fa(s) - fb(s))
    out.sort()
    return out[int(0.025 * n)], out[int(0.975 * n)]


def main():
    R = {a: load(a) for a, _ in ARMS}
    lat = json.load(open(os.path.join(D, "latency.json")))
    by = {a: {} for a in R}
    for a, rows in R.items():
        for r in rows:
            by[a].setdefault(r["conv"], []).append(r)
    convs = sorted(by["s1"])
    res = {}
    for a, _ in ARMS:
        ir, cr = intent_rows(R[a]), change_rows(R[a])
        tok = [r["tokens"] for r in R[a] if "error" not in r]
        res[a] = {"acc": acc(ir), "n_int": len(ir), "chg_said": prf(cr, a, "said"), "chg_label": prf(cr, a, "label"),
                  "n_chg": len(cr), "pos": sum(1 for r in cr if r["gold_change"]), "tok": sum(tok) / len(tok),
                  "lat": lat[a]["median_s"], "err": sum(1 for r in R[a] if "error" in r)}
    # (a) ReAct: action-based detection on the same transcripts
    is_h = os.path.basename(D).endswith("_H")
    mcsv = ("results/v3_H8b_analysis/metrics_runs.csv", ("1",)) if is_h else ("results/v2_S_analysis/metrics_runs.csv", ("2", "3"))
    a_det = []
    with open(os.path.join(ROOT, mcsv[0]), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["setup"] == "react" and r["round"] in mcsv[1] and r["goal_change_detected"] not in ("", "nan"):
                a_det.append(float(r["goal_change_detected"]))
    # sensitivity (post-hoc, PREREG_v4): drop each conversation's last customer turn (mostly "thank you")
    last = {}
    for r in R["s1"]:
        last[r["conv"]] = max(last.get(r["conv"], 0), r["t"])
    for a in res:
        nl = [r for r in intent_rows(R[a]) if not (r["t"] == last[r["conv"]] and r["t"] > 0)]
        res[a]["acc_nolast"] = acc(nl)
        res[a]["n_nolast"] = len(nl)

    def sub(a, cs, kind):
        rows = [r for c in cs for r in by[a][c]]
        if kind == "acc":
            return acc(intent_rows(rows)) or 0.0
        return prf(change_rows(rows), a, "said")[2]
    ci_acc = boot_diff(lambda s: sub("s1", s, "acc"), lambda s: sub("b27", s, "acc"), convs)
    ci_f1 = boot_diff(lambda s: sub("s1", s, "f1"), lambda s: sub("b27", s, "f1"), convs)
    s, b, e = res["s1"], res["b27"], res["b8"]
    title = ("H set (fresh ReAct transcripts from v3 stage 2, actor 8B)" if is_h else
             "S rounds 2-3, 100 fresh ReAct transcripts")
    L = [f"# v4 perception test ({title})", "",
         f"intent items: {s['n_int']} · change items: {s['n_chg']} ({s['pos']} real changes) · errors: "
         + ", ".join(f"{a} {res[a]['err']}" for a, _ in ARMS), "",
         "| arm | intent acc | change P | change R | change F1 | change F1 (label diff) | median latency s | LLM tokens / decision |",
         "|---|---|---|---|---|---|---|---|"]
    for a, name in ARMS:
        r = res[a]
        p, rc, f1 = r["chg_said"]
        L.append(f"| {name} | {r['acc']:.3f} | {p:.2f} | {rc:.2f} | {f1:.2f} | {r['chg_label'][2]:.2f} | "
                 f"{r['lat']:.3f} | {r['tok']:.0f} |")
    L.append(f"| (a) ReAct (no perceiver; action-based detection) | — | — | {sum(a_det)/len(a_det):.2f} | — | — | — | 0 |")
    L += ["", "Sensitivity (post-hoc): intent acc without each conversation's last turn: " +
          ", ".join(f"{a} {res[a]['acc_nolast']:.3f}" for a, _ in ARMS) + f" (n={res['s1']['n_nolast']})"]
    L += ["", f"(c) − (b-27B): intent acc {s['acc'] - b['acc']:+.3f} (95% CI {ci_acc[0]:+.3f} to {ci_acc[1]:+.3f}); "
          f"change F1 {s['chg_said'][2] - b['chg_said'][2]:+.3f} (95% CI {ci_f1[0]:+.3f} to {ci_f1[1]:+.3f})", "",
          "**Pre-registered hypotheses**",
          f"- Q1 intent acc (c) ≥ (b-27B) − 0.02: {s['acc']:.3f} vs {b['acc'] - 0.02:.3f} → {'PASS' if s['acc'] >= b['acc'] - 0.02 else 'FAIL'}",
          f"- Q2 change F1 (c) ≥ (b-27B) − 0.05: {s['chg_said'][2]:.2f} vs {b['chg_said'][2] - 0.05:.2f} → "
          f"{'PASS' if s['chg_said'][2] >= b['chg_said'][2] - 0.05 else 'FAIL'}",
          f"- Q3 latency (c) ≤ 0.5 × (b-27B): {s['lat']:.3f} vs {0.5 * b['lat']:.3f} → {'PASS' if s['lat'] <= 0.5 * b['lat'] else 'FAIL'}",
          f"- Q4 (c) ≥ (b-8B) on both: acc {s['acc']:.3f} vs {e['acc']:.3f}, F1 {s['chg_said'][2]:.2f} vs {e['chg_said'][2]:.2f} → "
          f"{'PASS' if s['acc'] >= e['acc'] and s['chg_said'][2] >= e['chg_said'][2] else 'FAIL'}"]
    out = "\n".join(L) + "\n"
    open(os.path.join(D, "summary.md"), "w", encoding="utf-8").write(out)
    print(out)


if __name__ == "__main__":
    main()
