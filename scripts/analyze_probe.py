"""Score the E-probe (docs/PREREG_v3.md, Q1/P1). Reads results/probe/*.jsonl, writes results/probe/summary.md."""
import glob
import json
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASKS = [("intent", "perception"), ("goal_changed", "perception"), ("needs_human", "policy"), ("achievable", "policy")]
TH = 0.5  # System 1 yes/no cut = c1 thresholds (tau_goal_change, tau_human, tau_achievable are all 0.5)


def load(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def bal_acc(gold, pred):
    pos = [p for g, p in zip(gold, pred) if g]
    neg = [p for g, p in zip(gold, pred) if not g]
    if not pos or not neg:
        return None
    return (sum(1 for p in pos if p) / len(pos) + sum(1 for p in neg if not p) / len(neg)) / 2


def auroc(gold, score):
    pos = [s for g, s in zip(gold, score) if g]
    neg = [s for g, s in zip(gold, score) if not g]
    if not pos or not neg:
        return None
    w = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return w / (len(pos) * len(neg))


def score(rows, task, who):
    rows = [r for r in rows if r["task"] == task and "error" not in r]
    gold = [r["gold"] for r in rows]
    if task == "intent":
        acc = sum(r["pred"] == r["gold"] for r in rows) / max(len(rows), 1)
        return {"n": len(rows), "score": acc, "auroc": None, "lat": st.median([r["lat"] for r in rows]) if rows else None}
    if who == "s1":
        pred = [r["p"] >= TH for r in rows]
        au = auroc(gold, [r["p"] for r in rows])
    else:
        pred = [bool(r["pred"]) for r in rows]
        au = None
    return {"n": len(rows), "pos": sum(gold), "score": bal_acc(gold, pred), "auroc": au,
            "lat": st.median([r["lat"] for r in rows]) if rows else None}


def f(x, d=2):
    return "—" if x is None else f"{x:.{d}f}"


def main():
    files = {os.path.basename(p)[:-6]: load(p) for p in sorted(glob.glob(os.path.join(ROOT, "results", "probe", "*.jsonl")))}
    order = ["s1"] + [k for k in files if k != "s1"]
    lines = ["# E-probe: System 1 vs System 2 on the same questions", "",
             "score = accuracy (intent, 12 choices) or balanced accuracy (yes/no). System 1 yes/no cut 0.5 (c1).",
             "AUROC = System 1 probability only. lat = median seconds per question.", "",
             "| task | kind | n (pos) | " + " | ".join(order) + " | S1 AUROC | " +
             " | ".join(f"lat {k}" for k in order) + " |",
             "|---|---|---|" + "---|" * (2 * len(order) + 1)]
    res = {}
    for task, kind in TASKS:
        sc = {k: score(files[k], task, "s1" if k == "s1" else "s2") for k in order}
        res[task] = sc
        n = sc["s1"]
        lines.append(f"| {task} | {kind} | {n['n']}" + (f" ({n.get('pos')})" if n.get("pos") is not None else "") + " | " +
                     " | ".join(f(sc[k]["score"]) for k in order) + f" | {f(sc['s1']['auroc'])} | " +
                     " | ".join(f(sc[k]["lat"], 3) for k in order) + " |")
    if "s2_27b" in res["intent"]:
        lines += ["", "**P1 (pre-registered):** perception gap (27B − S1) ≤ 0.10 and policy gap ≥ 0.15"]
        for task, kind in TASKS:
            a, b = res[task]["s2_27b"]["score"], res[task]["s1"]["score"]
            if a is not None and b is not None:
                lines.append(f"- {task} ({kind}): gap {a - b:+.2f}")
    out = "\n".join(lines) + "\n"
    with open(os.path.join(ROOT, "results", "probe", "summary.md"), "w", encoding="utf-8") as fh:
        fh.write(out)
    print(out)


if __name__ == "__main__":
    main()
