# PREREG v8 — System 1 + LLM working together (confirmatory)

Locked 2026-11-19, before any v8 data is collected.

## Why

v7a (exploratory, post-hoc) suggested that a **router** — System 1 answers when its confidence ≥ 0.7, otherwise the
27B answers — is more accurate than the 27B alone on real user sentences (MASSIVE th: 523 vs 503, en: 526 vs 513),
while calling the 27B on only ~16 % of items. Because that was found by looking at data already seen, v8 re-tests it
on data that no experiment has used.

## Data (new, never used before)

- **Primary:** MASSIVE 1.1 **dev** partition (all earlier work used only `test`): 600 th-TH + 600 en-US utterances,
  sampled with `random.Random(8)`, 18 domains, gold = `scenario`.
- **Secondary (descriptive):** v6 customer-script turns, **wordings 2 and 3** (v7a used wording 1 only), same item
  construction as v7a (closing turn and two-change stories dropped).

## Readers (identical items, identical prompts to v7a)

- `s1` — System 1 0.8B choice + confidence (`ask_s1` of perception_v7a.py)
- `lp27` — 27B, one letter, confidence from top_logprobs (`ask_lp` of perception_v7a.py)
- Run with **1 worker** (sequential) so latency is valid.

## Router (fixed, not tuned)

`router = s1 if s1.conf >= 0.7 else lp27`. 0.7 = `tau_act` in `configs/thresholds.json`, set before any experiment.
No other threshold will be reported as the main result.

## Hypotheses and pass rules

- **H8-1 (main):** on MASSIVE dev th+en pooled (1,200 items), router accuracy > lp27 accuracy, McNemar exact two-sided
  p < 0.05, **and** router ≥ lp27 in each language separately.
- **H8-2 (cost):** share of items sent to the 27B ≤ 25 %.
- **Secondary, no pass rule:** script wordings 2–3 (we expect the 27B alone to be better here, as in v7a, because
  System 1 reads one message at a time); router vs s1 alone; median latency per item for s1, lp27 and the router
  (router latency = s1 latency + lp27 latency when routed).

Whatever the outcome, all of it is reported (slides, video, paper). A failed H8-1 means the v7a router result was
luck and will be described that way.
