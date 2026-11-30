"""OpenAI-compatible chat client (vLLM or Ollama) that returns parsed JSON + usage + latency."""
import json
import re
import time

import requests


def parse_json(text: str):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    # drop a <think>…</think> block if the model emitted one
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                pass
    return None


class LLMClient:
    def __init__(self, base_url, model, api_key="EMPTY", timeout=180, extra_body=None, use_schema=True):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        self.headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        self.timeout = timeout
        self.extra_body = extra_body or {}
        self.use_schema = use_schema

    def chat_json(self, messages, schema=None, temperature=0.0, max_tokens=700, seed=None):
        """Returns (obj or None, info) where info = {latency_s, prompt_tokens, completion_tokens, raw}."""
        body = {"model": self.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
        if seed is not None:
            body["seed"] = seed
        if schema is not None and self.use_schema:
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "out", "schema": schema}}
        body.update(self.extra_body)
        t0 = time.perf_counter()
        last_err = None
        for attempt in range(3):
            try:
                r = requests.post(self.url, headers=self.headers, json=body, timeout=self.timeout)
                if r.status_code == 400 and "response_format" in body:
                    body.pop("response_format")  # server does not support schemas: fall back to prompting
                    continue
                r.raise_for_status()
                data = r.json()
                raw = data["choices"][0]["message"].get("content") or ""
                usage = data.get("usage") or {}
                obj = parse_json(raw)
                return obj, {"latency_s": time.perf_counter() - t0,
                             "prompt_tokens": usage.get("prompt_tokens", 0),
                             "completion_tokens": usage.get("completion_tokens", 0), "raw": raw}
            except Exception as e:  # network hiccup / server overloaded
                last_err = e
                time.sleep(2 * (attempt + 1))
        return None, {"latency_s": time.perf_counter() - t0, "prompt_tokens": 0, "completion_tokens": 0,
                      "raw": f"ERROR: {last_err}"}


class MockLLM:
    """Tiny rule-based stand-in so the pipeline can be smoke-tested without a GPU."""

    def __init__(self, role="agent"):
        self.role = role
        self.model = "mock"

    def chat_json(self, messages, schema=None, temperature=0.0, max_tokens=700, seed=None):
        time.sleep(0.01)
        sys_txt = messages[0]["content"]
        last = messages[-1]["content"]
        info = {"latency_s": 0.01, "prompt_tokens": sum(len(m["content"]) // 4 for m in messages),
                "completion_tokens": 30, "raw": ""}
        if "You are a CUSTOMER" in sys_txt:
            n_user_turns = sum(1 for m in messages if m["role"] == "assistant")
            done = n_user_turns >= 2
            return {"message": "ขอบคุณค่ะ เรียบร้อยแล้ว" if done else "รหัสคือ O1001 ค่ะ",
                    "goal_change_now": n_user_turns == 1 and "CHANGE" in sys_txt, "done": done}, info
        if "You are the GOAL MONITOR" in sys_txt:
            return {"intent": "order_status", "intent_confidence": 0.8, "goal_changed": False,
                    "needs_human": False, "achievable": True}, info
        # agent: look up once, then reply
        if "OBSERVATION" in last:
            return {"thought": "done", "tool": "reply_to_customer", "args": {},
                    "message": "ตรวจสอบให้แล้วค่ะ"}, info
        return {"thought": "look up", "tool": "find_order", "args": {"order_id": "O1001"}, "message": ""}, info
