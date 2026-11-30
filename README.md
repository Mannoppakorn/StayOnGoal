# StayOnGoal: a small decision model as a free goal-note keeper for a 27B customer-support agent

CPE 633 Cognitive Computing term project. Noppakorn Sorndech (69070701618),
Department of Computer Engineering, King Mongkut's University of Technology Thonburi.

The paper is in [`paper/StayOnGoal_paper.pdf`](paper/StayOnGoal_paper.pdf). The numbers in it can be recomputed
from the logs in this repository with [`StayOnGoal_results.ipynb`](StayOnGoal_results.ipynb).

## Idea

Customers rarely say everything in one message: they give details piece by piece, add side talk and change
their minds, and LLM agents get lost. StayOnGoal is a dual-process agent:

- **System 1**: OpenThai-SystemOne (0.8B). It writes no text; it picks one option from a list with a confidence.
  At every customer message it keeps a short **goal note** (goal + message kind + confidence). Below 70% confidence
  the note says "unsure" instead of guessing.
- **System 2**: OpenThai 2.0 (27B), served with vLLM. It replies and calls tools under an explicit business policy,
  reading the note instead of re-reading the whole chat for the goal.

## The two tests (both pre-registered)

| test | data | result |
|---|---|---|
| **Test 1**: can System 1 tell what a customer wants from one sentence? ([`docs/PREREG_v8.md`](docs/PREREG_v8.md)) | 1,200 unseen MASSIVE sentences, Thai + English | System 1 answers, asks the 27B below 70% confidence: **1,045 vs 1,018** correct for the 27B alone (McNemar p = 0.0016), only **15.7%** sent to the 27B, 27B tokens per sentence **340 → 53** |
| **Test 2**: does a goal note help the 27B in a whole conversation? ([`docs/PREREG_v9.md`](docs/PREREG_v9.md)) | 88 shop + airline stories, told as CONCAT / SHARDED / NOISY | on NOISY, bot c (System 1 note) is about as accurate as bot a (no note) and bot b (27B-written note): **77 vs 80 vs 80**, with the fewest 27B tokens (**85%** of a, **70%** of b); failed or repeated tool calls **94 → 15** |

Bots compared in Test 2 (the 27B answers every message in all of them):

| bot | goal note | log folder |
|---|---|---|
| a | none | `results/v9/runs/noisy/a` |
| b | written by the 27B | `results/v9/runs/noisy/bturn` |
| c | written by System 1 | `results/v9/runs/noisy/cturn3` |
| control | none, same every-message format | `results/v9/runs/noisy/aturn` |

## Layout

```
stayongoal/   agents.py (ReAct actor) · agents_v9e.py (goal note, scope, "unsure") · system1.py · llm.py
              env.py (shop + airline tools and policy) · simulator.py · metrics.py · runner.py
scripts/      perception_v8.py + run_v8.sh (Test 1) · make_shards_v9.py, run_v9.py + run_v9*.sh (Test 2)
              start_servers.sh · start_system1.sh · setup.sh
data/         scenarios.json, shards_v9.json (stories and gold labels) · build_*.py
docs/         pre-registrations PREREG_v2–v9.md · slides (story_b_bi.html) · result pages
results/      v8/ (Test 1 logs) · v9/runs/noisy/{a,bturn,cturn3,aturn} (Test 2 logs) · perception_massive*/
paper/        paper_en.html → StayOnGoal_paper.pdf (build_pdf.py) · figures
```

## Reproduce

Recompute every number in the paper from the included logs (no GPU needed):

```bash
pip install -r requirements.txt pandas jupyter
jupyter notebook StayOnGoal_results.ipynb
```

Re-run the experiments (Linux, one NVIDIA A100 80 GB, Python 3.10+; about 60 GB of GPU memory for the 27B in bf16):

```bash
bash scripts/setup.sh            # venv, packages, models
bash scripts/start_servers.sh    # 27B (vLLM) + System 1 server
bash scripts/run_v8.sh           # Test 1
bash scripts/run_v9.sh           # Test 2 (then run_v9f.sh for the final c bot)
```

`scripts/a100_env.sh` sets the project folder (`STAYONGOAL_DIR`, default `~/StayOnGoal`), caches and ports; edit it for your own machine.

## Data sources

Stories adapted from τ-bench (retail, airline) and ABCD, localised to a Thai shop and airline.
Test 1 uses MASSIVE 1.1 (th-TH, en-US). Models: iApp Technology OpenThai-SystemOne and OpenThai 2.0 (27B).
All customers in the stories are simulated; no real customer data is included.
