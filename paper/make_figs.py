"""Figures for the paper, computed from results/ (python paper/make_figs.py -> paper/fig_*.svg)."""
import os
import statistics as st
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "promo", "v9"))
sys.path.insert(0, os.path.join(HERE, ".."))
import build_v9 as B  # noqa: E402
import build_story_a as SA  # noqa: E402
import build_story_b as SB  # noqa: E402

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8,
                     "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "none"})
M = B.load()
BOTS = [("a", "a: no note", "#7A8796"), ("bturn", "b: 27B note", "#C27A12"), ("cturn3", "c: S1 note", "#0B8577"),
        ("aturn", "control", "#B8C0C8")]
k, _ = SB.latency_fit([s for s, _, _ in BOTS])
out_a = st.mean(c["completion_tokens"] for _, cs in SB.act_calls("a") for c in cs)

fig, ax = plt.subplots(1, 3, figsize=(7.0, 1.9))
names = [n for _, n, _ in BOTS]
cols = [c for _, _, c in BOTS]
ok = [B.agg(M, "noisy", s)["ok"] for s, _, _ in BOTS]
tok = [B.agg(M, "noisy", s)["tok_med"] for s, _, _ in BOTS]
meas = [SA.times("noisy", s)[1] for s, _, _ in BOTS]
eq = []
for s, _, _ in BOTS:
    t = SB.time_split(s, k[2], out_a)
    eq.append(t["s1"] + t["note"] + t["act_eq"])
for a, vals, title, fmt in ((ax[0], ok, "(a) Tasks done right (of 88)", "{:.0f}"),
                            (ax[1], tok, "(b) 27B tokens per chat (median)", "{:,.0f}")):
    bars = a.barh(names[::-1], vals[::-1], color=cols[::-1])
    a.set_title(title, fontsize=8)
    for b_, v in zip(bars, vals[::-1]):
        a.text(b_.get_width(), b_.get_y() + b_.get_height() / 2, " " + fmt.format(v), va="center", fontsize=7)
    a.set_xlim(0, max(vals) * 1.25)
y = range(len(names))
ax[2].barh([names[i] for i in reversed(y)], eq[::-1], color=cols[::-1], label="same answer length (est.)")
ax[2].scatter(meas[::-1], [names[i] for i in reversed(y)], marker="|", s=120, color="black", zorder=3, label="measured (median)")
for i, v in enumerate(eq[::-1]):
    ax[2].text(max(v, meas[::-1][i]) + 0.2, i, f"{v:.1f} / {meas[::-1][i]:.1f}", va="center", fontsize=7)
ax[2].set_title("(c) Wait per message (s)", fontsize=8)
ax[2].set_xlim(0, 13.5)
# legend explained in the caption (bars = estimate, ticks = measured)
plt.tight_layout(pad=0.3)
plt.savefig(os.path.join(HERE, "fig_results.svg"))

# latency model: one point per 27B act call (a, b, c), output tokens vs seconds
fig, a = plt.subplots(figsize=(3.4, 1.9))
for s, n, c in BOTS[:3]:
    xs, ys = [], []
    for _, cs in SB.act_calls(s):
        for x in cs:
            xs.append(x["completion_tokens"]); ys.append(x["latency_s"])
    a.scatter(xs, ys, s=2, alpha=0.25, color=c, label=n, rasterized=True)
xx = [0, 600]
a.plot(xx, [k[0] + k[1] * 850 + k[2] * x for x in xx], color="black", lw=1, label="fit (850 input tokens)")
a.set_xlabel("output tokens per 27B call"); a.set_ylabel("seconds")
a.set_xlim(0, 600); a.set_ylim(0, 30)
a.legend(fontsize=6, frameon=False, markerscale=4)
plt.tight_layout(pad=0.3)
plt.savefig(os.path.join(HERE, "fig_latency.svg"))
print("fit", k, "out_a", out_a, "eq", [round(x, 2) for x in eq], "meas", [round(x, 2) for x in meas])
