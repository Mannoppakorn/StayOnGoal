"""Aggregates run logs into tables and figures for the paper and slides.

  python scripts/analyze.py                       # results/runs -> results/summary.md, figures/, csv
  python scripts/analyze.py --runs results/mock_runs --out results/mock_analysis
"""
import argparse
import glob
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from stayongoal.agents import SETUP_LABEL, SETUPS  # noqa: E402
from stayongoal.metrics import score  # noqa: E402
from stayongoal.runner import ROOT  # noqa: E402

COLORS = {"react": "#9aa5b1", "react_check": "#5b54c9", "stayongoal": "#7fc8bf", "stayongoal_v2": "#0f8a7e", "stayongoal_v2a2": "#d08a2e", "stayongoal_dp": "#c2477a", "stayongoal_v4": "#0f8a7e"}


def fmt(m, s):
    return f"{m:.2f} ± {s:.2f}" if pd.notna(s) else f"{m:.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=os.path.join(ROOT, "results", "runs"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results"))
    a = ap.parse_args()
    files = glob.glob(os.path.join(a.runs, "*", "*.json"))
    if not files:
        sys.exit(f"no run logs in {a.runs}")
    rows = []
    for fp in files:
        with open(fp, encoding="utf-8") as f:
            rows.append(score(json.load(f)))
    df = pd.DataFrame(rows)
    os.makedirs(os.path.join(a.out, "figures"), exist_ok=True)
    df.to_csv(os.path.join(a.out, "metrics_runs.csv"), index=False)

    setups = [s for s in SETUPS if s in set(df.setup)]
    # ---- main table: mean over runs, ± std across rounds (of the per-round mean)
    cols = [("success", "Task success"), ("goal_accuracy", "Goal accuracy"),
            ("goal_change_detected", "Goal-change detected"), ("goal_change_latency", "Detection latency (turns)"),
            ("loop_events", "Loops / episode"), ("off_goal_actions", "Off-goal actions / episode"),
            ("steps", "Steps (tool calls) / episode"), ("agent_time_s", "Agent time / episode (s)"),
            ("agent_time_per_turn_s", "Agent time / turn (s)"), ("s2_calls", "System 2 calls / episode"),
            ("s2_tokens", "System 2 tokens / episode"), ("s1_calls", "System 1 calls / episode")]
    lines = ["| Metric | " + " | ".join(SETUP_LABEL[s] for s in setups) + " |",
             "|---|" + "---|" * len(setups)]
    summary = {}
    for c, name in cols:
        cells = []
        for s in setups:
            d = df[df.setup == s]
            per_round = d.groupby("round")[c].mean()
            m = d[c].mean()
            cells.append("—" if pd.isna(m) else fmt(m, per_round.std() if len(per_round) > 1 else float("nan")))
            summary.setdefault(s, {})[c] = None if pd.isna(m) else round(float(m), 4)
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    ho = df[df.handoff_expected == 1]
    ho_lines = ["| Hand-off (human-in-the-loop) | " + " | ".join(SETUP_LABEL[s] for s in setups) + " |",
                "|---|" + "---|" * len(setups)]
    for name, sub, col in [("Transferred when required (recall)", ho, "handoff_done"),
                           ("Hand-off decision correct, all episodes", df, "handoff_correct")]:
        ho_lines.append(f"| {name} | " + " | ".join(f"{sub[sub.setup == s][col].mean():.2f}" for s in setups) + " |")
    by_cat = df.pivot_table(index="category", columns="setup", values="success", aggfunc="mean")[setups]
    by_lang = df.pivot_table(index="lang", columns="setup", values="success", aggfunc="mean")[setups]
    gc = df[df.has_goal_change == 1].pivot_table(index="setup", values=["success", "goal_change_detected"],
                                                 aggfunc="mean").reindex(setups)

    n_rounds = df["round"].nunique()
    md = [f"# StayOnGoal results\n\nRuns: {len(df)} conversations = {df.scenario_id.nunique()} scenarios x "
          f"{len(setups)} setups x {n_rounds} round(s). Mean over episodes; ± = std of per-round means.\n",
          "## Main table\n", *lines, "\n## Hand-off\n", *ho_lines,
          "\n## Success by category\n", by_cat.round(2).to_markdown(),
          "\n\n## Success by language\n", by_lang.round(2).to_markdown(),
          "\n\n## Goal-change scenarios only\n", gc.round(2).to_markdown(),
          "\n\n## End reasons\n", pd.crosstab(df.setup, df.end_reason).to_markdown()]
    if "react_check" in summary and "stayongoal" in summary:
        b, c = summary["react_check"], summary["stayongoal"]
        if b.get("agent_time_s"):
            md.append(f"\n\n**Speed-up (b → c):** agent time per episode {b['agent_time_s']:.1f}s → "
                      f"{c['agent_time_s']:.1f}s ({100 * (1 - c['agent_time_s'] / b['agent_time_s']):.0f}% less); "
                      f"System 2 tokens {b['s2_tokens']:.0f} → {c['s2_tokens']:.0f}.")
    with open(os.path.join(a.out, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # ---- figures
    def bar(col, title, fname, ylabel, sub=None):
        d = (sub if sub is not None else df)
        g = d.groupby("setup")[col]
        m = g.mean().reindex(setups)
        e = d.groupby(["setup", "round"])[col].mean().groupby("setup").std().reindex(setups) if n_rounds > 1 else None
        fig, ax = plt.subplots(figsize=(4.2, 3.0), dpi=200)
        ax.bar([SETUP_LABEL[s] for s in setups], m.values, yerr=None if e is None else e.values, capsize=4,
               color=[COLORS[s] for s in setups])
        ax.set_title(title, fontsize=10)
        ax.set_ylabel(ylabel, fontsize=9)
        ax.tick_params(axis="x", labelsize=7)
        ax.spines[["top", "right"]].set_visible(False)
        for i, v in enumerate(m.values):
            ax.text(i, v, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(a.out, "figures", fname))
        plt.close(fig)

    bar("success", "Task success rate", "success.png", "success rate")
    bar("agent_time_s", "Agent time per conversation", "agent_time.png", "seconds")
    bar("s2_tokens", "System 2 tokens per conversation", "s2_tokens.png", "tokens")
    bar("loop_events", "Loop events per conversation", "loops.png", "count")
    if (df.has_goal_change == 1).any():
        bar("goal_change_detected", "Goal change detected", "goal_change.png", "rate", df[df.has_goal_change == 1])
    # time breakdown System 1 vs System 2
    fig, ax = plt.subplots(figsize=(4.2, 3.0), dpi=200)
    t = df.groupby("setup")[["s2_time_s", "s1_time_s"]].mean().reindex(setups)
    ax.bar([SETUP_LABEL[s] for s in setups], t.s2_time_s, color="#5b54c9", label="System 2 (large LLM)")
    ax.bar([SETUP_LABEL[s] for s in setups], t.s1_time_s, bottom=t.s2_time_s, color="#0f8a7e",
           label="System 1 (0.8B)")
    ax.set_ylabel("model time per conversation (s)", fontsize=9)
    ax.tick_params(axis="x", labelsize=7)
    ax.legend(fontsize=7, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(a.out, "figures", "time_breakdown.png"))
    plt.close(fig)
    print("\n".join(md))
    print(f"\nwrote {a.out}/summary.md, metrics_runs.csv, figures/")


if __name__ == "__main__":
    main()
