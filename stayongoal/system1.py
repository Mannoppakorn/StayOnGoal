"""Client for OpenThai-SystemOne (System 1).

OpenThai-SystemOne is a 0.8B *decision* model: it does not write text. We send a state and typed
questions and get back probabilities (+ confidence). Ollama build API (see model card):

    POST {base}/v1/systemone
    {"model": "...", "state": {...} | "text",
     "questions": {"name": {"type": "choice", "instructions": "...", "criteria": {"opt": "desc", ...}},
                   "name2": {"type": "noul", "instructions": "..."}}}
    -> {"answers": {"name": {"choice": "opt", "probabilities": {...}, "confidence": 0.93},
                    "name2": {"noul": 0.81}}, "usage": {...}}

Max 26 options per choice question in the Ollama build.
If the endpoint shape differs on your Ollama version, only `_normalize` / `ask` need adjusting.
"""
import time

import requests


class System1Client:
    def __init__(self, base_url="http://localhost:11434", model="iapp/openthai-systemone:0.8b", timeout=60):
        self.url = base_url.rstrip("/") + "/v1/systemone"
        self.model = model
        self.timeout = timeout

    def ask(self, state, questions):
        """Returns (answers, info). answers[name] = {"choice", "probabilities", "confidence"} or {"yes": p}."""
        body = {"model": self.model, "state": state, "questions": questions}
        t0 = time.perf_counter()
        last_err = None
        for attempt in range(3):
            try:
                r = requests.post(self.url, json=body, timeout=self.timeout)
                r.raise_for_status()
                data = r.json()
                usage = data.get("usage") or {}
                return self._normalize(data.get("answers", {}), questions), {
                    "latency_s": time.perf_counter() - t0,
                    "prompt_tokens": usage.get("prompt_tokens", usage.get("input_tokens", 0)),
                    "completion_tokens": usage.get("completion_tokens", 0)}
            except Exception as e:
                last_err = e
                time.sleep(1 + attempt)
        raise RuntimeError(f"System 1 call failed: {last_err}")

    @staticmethod
    def _normalize(answers, questions):
        out = {}
        for name, q in questions.items():
            a = answers.get(name, {}) or {}
            if q["type"] == "noul":
                p = a.get("noul", a.get("yes", a.get("probability")))
                if isinstance(p, dict):
                    p = p.get("yes", p.get("probability", 0.5))
                out[name] = {"yes": float(p if p is not None else 0.5)}
            else:
                probs = a.get("probabilities") or {}
                if isinstance(probs, list):  # list aligned with criteria order
                    probs = dict(zip(list(q["criteria"].keys()), probs))
                choice = a.get("choice") or (max(probs, key=probs.get) if probs else None)
                conf = a.get("confidence", probs.get(choice) if probs else 0.0)
                out[name] = {"choice": choice, "probabilities": probs, "confidence": float(conf or 0.0),
                             "abstain": a.get("abstain")}
        return out


class MockSystem1:
    """Keyword stand-in for smoke tests (no model)."""

    def ask(self, state, questions):
        time.sleep(0.002)
        text = str(state).lower()
        out = {}
        for name, q in questions.items():
            if q["type"] == "noul":
                p = 0.1
                if name == "needs_human" and any(k in text for k in ["คุยกับคน", "human", "manager", "ฟ้อง"]):
                    p = 0.9
                if name == "goal_changed" and any(k in text for k in ["เปลี่ยนใจ", "ยกเลิกเลย", "instead"]):
                    p = 0.85
                if name == "achievable":
                    p = 0.2 if "error" in text else 0.9
                out[name] = {"yes": p}
            else:
                opts = list(q["criteria"].keys())
                choice = opts[0]
                for o in opts:
                    if o.split("_")[0] in text:
                        choice = o
                        break
                out[name] = {"choice": choice, "probabilities": {choice: 0.8}, "confidence": 0.8}
        return out, {"latency_s": 0.002, "prompt_tokens": 200, "completion_tokens": 1}
