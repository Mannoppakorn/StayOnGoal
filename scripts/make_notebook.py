"""Build StayOnGoal_results.ipynb: code + saved outputs, computed from the A100 result logs in results/.

  python scripts/make_notebook.py      (run from the project root)

No jupyter needed: each code cell is executed here in one shared namespace; stdout, the value of the last
expression (DataFrames as HTML), and matplotlib figures (PNG) are stored as the cell outputs.
"""
import ast
import base64
import contextlib
import io
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "StayOnGoal_results.ipynb")

CELLS = []


def md(text):
    CELLS.append(("markdown", text.strip("\n")))


def code(text):
    CELLS.append(("code", text.strip("\n")))


# ---------------------------------------------------------------- notebook content
md("""
# StayOnGoal: results from the A100 runs

This notebook recomputes the two result slides from the **raw logs written on the A100**:

| Part | Question | Data on disk |
|---|---|---|
| **Test 1** | Can System 1 tell what the customer wants from one sentence? | `results/v8/s1.jsonl`, `results/v8/lp27.jsonl` |
| **Test 2** | Does a goal note help the 27B, which must answer every message? | `results/v9/runs/noisy/<bot>/<story>.json` |

- **System 1** = OpenThai-SystemOne 0.8B (choice + confidence, no text, no LLM tokens)
- **System 2** = OpenThai 2.0 27B (vLLM, bf16, temperature 0)

The runs were made on the A100 with `bash scripts/run_v8.sh` (Test 1) and `python scripts/run_v9.py --v9e` / `--v9f` (Test 2). Pass criteria were locked before each run (`docs/PREREG_v8.md`, `docs/PREREG_v9.md`).
""")

code(r'''
import json, math, glob, statistics as st, sys, platform
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib.pyplot as plt

ROOT = Path.cwd()
while not (ROOT / "results").exists() and ROOT != ROOT.parent:
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT))
from stayongoal.metrics import score          # the same scorer used in every run

def mcnemar(w, l):
    """exact two-sided McNemar test: w = items only A got right, l = items only B got right"""
    n = w + l
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)

print("project:", ROOT)
print("python", platform.python_version(), "| pandas", pd.__version__)
print("Test 1 files:", sorted(p.name for p in (ROOT / "results/v8").glob("*.jsonl")))
for b in ("a", "bturn", "cturn3"):
    print(f"Test 2 logs, NOISY, bot {b}:", len(list((ROOT / f"results/v9/runs/noisy/{b}").glob("*.json"))), "stories")
''')

md("""
---
## Test 1 · Can System 1 tell what the customer wants from one sentence?

- **Data:** 600 Thai + 600 English real sentences from MASSIVE 1.1 *dev* (never used before), gold = one of 18 domains.
- **Readers:** System 1 alone (choice + confidence) · the 27B alone (one letter) · **Together**: System 1 answers first, and asks the 27B only when it is **below 70% sure**.
- **Locked criteria:** Together beats the 27B alone (McNemar p < 0.05, and not worse in each language), and sends ≤ 25% of sentences to the 27B.
""")

code(r'''
s1 = {r["id"]: r for r in map(json.loads, open(ROOT / "results/v8/s1.jsonl", encoding="utf-8"))}
lp = {r["id"]: r for r in map(json.loads, open(ROOT / "results/v8/lp27.jsonl", encoding="utf-8"))}
TAU = 0.7
rows = []
for k, r in s1.items():
    if k not in lp:
        continue
    use_27b = r["conf"] < TAU
    tog = lp[k] if use_27b else r
    rows.append(dict(set=r["set"], id=k, gold=r["gold"], s1=r["pred"], s1_conf=r["conf"], b27=lp[k]["pred"],
                     together=tog["pred"], sent_to_27b=use_27b, tok_27b=lp[k]["tokens"],
                     tok_together=lp[k]["tokens"] if use_27b else 0))
T1 = pd.DataFrame(rows)
T1["ok_s1"], T1["ok_27b"], T1["ok_tog"] = (T1.s1 == T1.gold), (T1.b27 == T1.gold), (T1.together == T1.gold)
print(len(T1), "sentences;", T1.set.value_counts().to_dict())
T1.head(5)[["set", "gold", "s1", "s1_conf", "b27", "together", "sent_to_27b"]]
''')

code(r'''
def t1_row(d, name):
    w = int((d.ok_tog & ~d.ok_27b).sum()); l = int((~d.ok_tog & d.ok_27b).sum())
    return {"set": name, "n": len(d), "System 1 alone": int(d.ok_s1.sum()), "27B alone": int(d.ok_27b.sum()),
            "Together": int(d.ok_tog.sum()), "sent to 27B": f"{d.sent_to_27b.mean():.1%}",
            "Together-only / 27B-only": f"{w} / {l}", "p (McNemar)": round(mcnemar(w, l), 4),
            "27B tokens per sentence": f"{d.tok_27b.mean():.0f} → {d.tok_together.mean():.0f}"}

dev = T1[T1.set.isin(["dev_th", "dev_en"])]
table1 = pd.DataFrame([t1_row(T1[T1.set == "dev_th"], "MASSIVE Thai"), t1_row(T1[T1.set == "dev_en"], "MASSIVE English"),
                       t1_row(dev, "MASSIVE all (main)"), t1_row(T1[T1.set == "script_w23"], "our script turns (secondary)")])
table1
''')

code(r'''
r = t1_row(dev, "all")
h1 = r["p (McNemar)"] < 0.05 and r["Together"] > r["27B alone"]
h2 = dev.sent_to_27b.mean() <= 0.25
print(f"H8-1  Together {r['Together']:,} vs 27B alone {r['27B alone']:,}, p = {r['p (McNemar)']}  ->", "PASS" if h1 else "not passed")
print(f"H8-2  sent to the 27B: {dev.sent_to_27b.mean():.1%} (limit 25%)  ->", "PASS" if h2 else "not passed")
print(f"27B tokens per sentence: 27B reads every one {dev.tok_27b.mean():.0f}  ->  only the unsure ones {dev.tok_together.mean():.0f}")

fig, ax = plt.subplots(figsize=(7, 2.2))
names = ["System 1 alone", "27B alone", "Together"]
vals = [r["System 1 alone"], r["27B alone"], r["Together"]]
bars = ax.barh(names[::-1], vals[::-1], color=["#C27A12", "#7A8796", "#0B8577"])
for b_, v in zip(bars, vals[::-1]):
    ax.text(v + 4, b_.get_y() + b_.get_height() / 2, f"{v:,}", va="center")
ax.set_xlim(900, 1080); ax.set_xlabel("correct sentences (axis starts at 900)"); ax.set_title(f"Test 1 · correct out of {len(dev):,} real sentences (MASSIVE dev, Thai + English)")
ax.spines[["top", "right"]].set_visible(False); plt.tight_layout()
''')

code(r'''
# Is System 1's confidence trustworthy on single sentences? (calibration)
bins = pd.cut(dev.s1_conf, [0, 0.5, 0.7, 0.9, 1.01], right=False, labels=["< 0.5", "0.5–0.7", "0.7–0.9", "≥ 0.9"])
dev.groupby(bins, observed=False).agg(sentences=("ok_s1", "size"), System1_accuracy=("ok_s1", "mean")).round(2)
''')

md("""
**Test 1 result:** Together is more accurate than the 27B alone (1,045 vs 1,018, p = 0.0016) while asking the 27B for only about 16% of sentences, and the 27B's tokens per sentence drop from 340 to 53. System 1's confidence tracks its accuracy (≥ 0.9 → 97% right). On single turns cut out of our multi-turn scripts (secondary set) the 27B alone is better, because those turns need the conversation context.
""")

md("""
---
## Test 2 · Result: c is about as accurate as a and b, with the fewest 27B tokens

The 27B must answer **every** customer message (in real life nobody knows when the customer is done). 88 scripted shop/airline stories, **NOISY** form (piece by piece + 4 side messages).

| Bot | Who writes the goal note | What the 27B gets at every message |
|---|---|---|
| **a** | no note | the whole chat history, full policy, all 13 tools |
| **b** | the 27B itself (one extra 27B call per message) | note + all messages + actions done, only the rules/tools of that goal |
| **c** | System 1 (no LLM tokens); below 70% sure → "unsure" | same as b |

**Locked criteria:** c vs a: not worse (McNemar) + fewer tokens + no longer measured wait · c vs b: not worse + fewer tokens.
""")

code(r'''
BOTS = {"a": "a · no note", "bturn": "b · 27B note", "cturn3": "c · System 1 note"}

def load(bot):
    return {Path(f).stem: json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(str(ROOT / f"results/v9/runs/noisy/{bot}/*.json")))}

def wait_per_message(log):
    """model time (System 1 + 27B) in each customer turn, averaged over the customer's messages"""
    t = {}
    for ev in log["trace"]:
        if ev.get("latency_s"):
            t[int(ev["turn"])] = t.get(int(ev["turn"]), 0.0) + float(ev["latency_s"])
    n = sum(1 for x in log["transcript"] if x["role"] == "customer")
    return st.mean(t.get(k, 0.0) for k in range(n))

LOGS = {b: load(b) for b in BOTS}
R = {}
for b, logs in LOGS.items():
    for sid, lg in logs.items():
        m = score(lg)
        R[(b, sid)] = dict(ok=m["success"], tokens=m["s2_tokens"], wait=wait_per_message(lg),
                           failed=sum(1 for c in lg["tool_calls"] if not c.get("ok", True)), repeats=lg["loop_events"])
ids = sorted({sid for (_, sid) in R})
table2 = pd.DataFrame([{"bot": BOTS[b],
                        "tasks done right (of 88)": sum(R[(b, s)]["ok"] for s in ids),
                        "27B tokens per chat (median)": f"{st.median(R[(b, s)]['tokens'] for s in ids):,.0f}",
                        "wait per message, s (median)": round(st.median(R[(b, s)]["wait"] for s in ids), 1),
                        "failed tool calls": sum(R[(b, s)]["failed"] for s in ids),
                        "repeated tool calls": sum(R[(b, s)]["repeats"] for s in ids)} for b in BOTS])
table2
''')

code(r'''
def pair(x, y):
    w = sum(1 for s in ids if R[(x, s)]["ok"] and not R[(y, s)]["ok"])
    l = sum(1 for s in ids if R[(y, s)]["ok"] and not R[(x, s)]["ok"])
    return w, l, mcnemar(w, l)

med = lambda b, f: st.median(R[(b, s)][f] for s in ids)
for x, y in (("cturn3", "a"), ("cturn3", "bturn"), ("bturn", "a")):
    w, l, p = pair(x, y)
    print(f"{BOTS[x]:20s} vs {BOTS[y]:20s}: only {x[0]} right {w}, only {y[0]} right {l}, p = {p:.3f}")

w, l, p = pair("cturn3", "a")
not_worse = w >= l or p >= 0.05
h1 = not_worse and med("cturn3", "tokens") < med("a", "tokens") and med("cturn3", "wait") <= med("a", "wait")
print(f"\nH9f-1 c vs a: not worse = {not_worse}; tokens {med('cturn3','tokens'):,.0f} vs {med('a','tokens'):,.0f} "
      f"({med('cturn3','tokens')/med('a','tokens'):.0%}); wait {med('cturn3','wait'):.1f} vs {med('a','wait'):.1f} s  ->", "PASS" if h1 else "not passed")
w, l, p = pair("cturn3", "bturn")
h2 = (w >= l or p >= 0.05) and med("cturn3", "tokens") < med("bturn", "tokens")
print(f"H9f-2 c vs b: p = {p:.3f}; tokens {med('cturn3','tokens'):,.0f} vs {med('bturn','tokens'):,.0f} "
      f"({med('cturn3','tokens')/med('bturn','tokens'):.0%})  ->", "PASS" if h2 else "not passed")
''')

md("""
### Why is a still fastest in measured time? Answer length.
Fit the time of every 27B call from the logs: time ≈ k0 + k_in × input tokens + k_out × output tokens. Then estimate each bot's wait per message if the 27B had written answers as long as a's.
""")

code(r'''
FIT = list(BOTS) + ["aturn"]   # the fit also uses the no-note control bot (same 27B, every-message format), as on the slide
LOGS["aturn"] = load("aturn")
calls = {b: [(lg, [c for c in lg["agent_calls"] if c["who"] == "system2" and c["purpose"] == "act"]) for lg in LOGS[b].values()] for b in FIT}
X = np.array([[1, c["prompt_tokens"], c["completion_tokens"]] for b in FIT for _, cs in calls[b] for c in cs], float)
y = np.array([c["latency_s"] for b in FIT for _, cs in calls[b] for c in cs])
k, *_ = np.linalg.lstsq(X, y, rcond=None)
r2 = 1 - ((y - X @ k) ** 2).sum() / ((y - y.mean()) ** 2).sum()
print(f"27B call time ≈ {k[0]:.2f} s + {k[1]*1000:.2f} ms × input token + {k[2]*1000:.0f} ms × output token   (R² = {r2:.2f}, {len(y):,} calls)")
out_a = st.mean(c["completion_tokens"] for _, cs in calls["a"] for c in cs)

def same_length(b):
    per = []
    for lg, cs in calls[b]:
        n = sum(1 for t in lg["transcript"] if t["role"] == "customer") or 1
        other = sum(c["latency_s"] for c in lg["agent_calls"] if not (c["who"] == "system2" and c["purpose"] == "act"))  # System 1 / note calls
        per.append((other + sum(c["latency_s"] + (out_a - c["completion_tokens"]) * k[2] for c in cs)) / n)
    return st.mean(per)

pd.DataFrame([{"bot": BOTS[b], "output tokens per 27B call": round(st.mean(c["completion_tokens"] for _, cs in calls[b] for c in cs)),
               "wait measured, s (median)": round(med(b, "wait"), 1),
               f"wait if answers were {out_a:.0f} tokens, s (estimate)": round(same_length(b), 1)} for b in BOTS])
''')

code(r'''
cols = ["#7A8796", "#C27A12", "#0B8577"]
names = list(BOTS.values())
fig, ax = plt.subplots(1, 3, figsize=(12, 2.6))
panels = [([sum(R[(b, s)]["ok"] for s in ids) for b in BOTS], "Tasks done right (of 88)", "{:.0f}"),
          ([med(b, "tokens") for b in BOTS], "27B tokens per chat (median)", "{:,.0f}"),
          ([same_length(b) for b in BOTS], "Wait per message, s (same answer length*)", "{:.1f}")]
for a_, (vals, title, fmt) in zip(ax, panels):
    bars = a_.barh(names[::-1], vals[::-1], color=cols[::-1])
    for b_, v in zip(bars, vals[::-1]):
        a_.text(v, b_.get_y() + b_.get_height() / 2, " " + fmt.format(v), va="center")
    a_.set_title(title); a_.set_xlim(0, max(vals) * 1.3); a_.spines[["top", "right"]].set_visible(False)
fig.suptitle("Test 2 · NOISY, 88 stories: c is about as accurate as a and b, with the fewest 27B tokens", y=1.04)
plt.tight_layout()
''')

md("""
### One real conversation: story S23 (Thai complaint)
What System 1 wrote in c's note at each message, and the tools each bot called.
""")

code(r'''
sid = "S23"
lc, la, lb = LOGS["cturn3"][sid], LOGS["a"][sid], LOGS["bturn"][sid]
notes = {int(e["turn"]): e["detail"] for e in lc["trace"] if e["kind"] == "note"}
acts = lambda lg, t: ", ".join(c["tool"] for c in lg["tool_calls"] if c["turn"] == t) or "—"
rows = []
for t in [x for x in la["transcript"] if x["role"] == "customer"]:
    k_ = t["turn"]; n = notes.get(k_, {})
    note = (n.get("goal") if n.get("goal_shown", True) else "unsure") + " · " + (n.get("msg_kind") if n.get("kind_shown", True) else "unsure")
    rows.append({"#": k_ + 1, "customer (Thai)": t["content"][:60], "c note (System 1)": f"{note} ({n.get('confidence', 0):.0%})",
                 "a tools": acts(la, k_), "b tools": acts(lb, k_), "c tools": acts(lc, k_)})
print("gold:", [x["tool"] for x in lc["gold"]["expected_actions"]],
      "| success: a", bool(score(la)["success"]), "· b", bool(score(lb)["success"]), "· c", bool(score(lc)["success"]))
print("27B tokens: a", score(la)["s2_tokens"], "· b", score(lb)["s2_tokens"], "· c", score(lc)["s2_tokens"])
pd.DataFrame(rows)
''')

md("""
**Test 2 result:** c is about as accurate as a and b (no significant difference) and uses the fewest 27B tokens (85% of a, 70% of b). c vs b **passes** the locked criteria; c vs a does **not**, only because its measured wait is longer. That is explained by answer length: writing a token takes about 460× longer than reading one, and a naturally writes shorter answers. Failed or repeated tool calls drop from 94 (a) to 8 (b) and 15 (c).
""")


# ---------------------------------------------------------------- execute + write
def run_cell(src, ns):
    outs = []
    buf = io.StringIO()
    tree = ast.parse(src)
    last = tree.body[-1] if tree.body and isinstance(tree.body[-1], ast.Expr) else None
    body = tree.body[:-1] if last is not None else tree.body
    value = None
    with contextlib.redirect_stdout(buf):
        exec(compile(ast.Module(body=body, type_ignores=[]), "<cell>", "exec"), ns)
        if last is not None:
            value = eval(compile(ast.Expression(last.value), "<cell>", "eval"), ns)
    if buf.getvalue():
        outs.append({"output_type": "stream", "name": "stdout", "text": buf.getvalue().splitlines(True)})
    for num in plt.get_fignums():
        f = plt.figure(num)
        png = io.BytesIO()
        f.savefig(png, format="png", dpi=110, bbox_inches="tight")
        outs.append({"output_type": "display_data", "metadata": {},
                     "data": {"image/png": base64.b64encode(png.getvalue()).decode(), "text/plain": ["<Figure>"]}})
    plt.close("all")
    if value is not None and not isinstance(value, (plt.Figure,)):
        data = {"text/plain": repr(value).splitlines(True)}
        if hasattr(value, "to_html"):
            data["text/html"] = value.to_html().splitlines(True)
        outs.append({"output_type": "execute_result", "execution_count": None, "metadata": {}, "data": data})
    return outs


os.chdir(ROOT)
ns = {"__name__": "__main__"}
nb_cells, n = [], 0
for kind, src in CELLS:
    if kind == "markdown":
        nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": src.splitlines(True)})
    else:
        n += 1
        outs = run_cell(src, ns)
        for o in outs:
            if o["output_type"] == "execute_result":
                o["execution_count"] = n
        nb_cells.append({"cell_type": "code", "execution_count": n, "metadata": {}, "outputs": outs, "source": src.splitlines(True)})
nb = {"cells": nb_cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                       "language_info": {"name": "python", "version": sys.version.split()[0]}},
      "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("wrote", OUT, "|", n, "code cells executed")
