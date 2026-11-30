"""v9e (docs/PREREG_v9.md, v9e section): the goal note FOCUSES the 27B at every turn.

The 27B actor is called at EVERY customer message (no skipping, unlike v9d c-turn), with a fresh context:
GOAL NOTE (goal + kind of the newest message) + all customer messages + what was already done. Its system
prompt holds only the policy section and tools of the domain the note points to (shop / flight / all).
  bturn  : the 27B keeps the note (one extra small 27B call per message; sees current goal + newest message).
  cturn2 : System 1 keeps the note (goal + confidence + kind); goal confidence < tau_act -> full prompt.
"""
import json

from .agents import ACTION_SCHEMA, Agent, Q_INTENT, is_thai
from .agents_v9 import KINDS, Q_KIND, TURN_NOTE, TurnAgent
from .env import POLICY, TOOL_SPECS
from .goals import GOALS, GOAL_IDS

_P_HEAD, _rest = POLICY.split("\nOrders:\n", 1)
_P_ORD, _rest = _rest.split("\nFlights:\n", 1)
_P_FLT, _P_ALL = _rest.split("\nAlways transfer_to_human", 1)
_P_ALL = "Always transfer_to_human" + _P_ALL
SHOP_GOALS = {"order_status", "cancel_order", "return_refund", "exchange_item", "change_address"}
FLIGHT_GOALS = {"change_flight", "cancel_reservation", "add_baggage"}
SHOP_TOOLS = ["find_order", "cancel_order", "update_address", "return_order", "exchange_order"]
FLIGHT_TOOLS = ["find_reservation", "search_flights", "change_flight", "cancel_reservation", "add_baggage"]
COMMON_TOOLS = ["file_complaint", "record_compliment", "transfer_to_human"]
TAU_NOTE = 0.7  # v9f c-turn3: "unsure" below this (the proposal's 0.7); configs tau_act on the A100 is 0.3 (MASSIVE calibration)
REPLY_TOOL = "\n- reply_to_customer(message) -> send a message to the customer and wait for their answer"


def scope_of(goals):
    """Which part of the policy/tool list the note points to: 'shop', 'flight' or 'all' (unsure or mixed)."""
    if goals and all(g in SHOP_GOALS for g in goals):
        return "shop"
    if goals and all(g in FLIGHT_GOALS for g in goals):
        return "flight"
    return "all"


def scoped_prompt(scope):
    if scope == "all":  # identical to setup (a)
        return POLICY, "\n".join(f"- {v}" for v in TOOL_SPECS.values()) + REPLY_TOOL
    pol = _P_HEAD + "\n" + ("Orders:\n" + _P_ORD if scope == "shop" else "Flights:\n" + _P_FLT) + "\n" + _P_ALL
    names = (SHOP_TOOLS if scope == "shop" else FLIGHT_TOOLS) + COMMON_TOOLS
    return pol, "\n".join(f"- {TOOL_SPECS[n]}" for n in names) + REPLY_TOOL


class ScopedActor(Agent):
    """Same ReAct actor as setup (a) (same text, temperature, JSON schema, step limit, loop guard), but the system
    prompt holds only the policy section + tools of the note's domain. Nothing is blocked: a tool outside the
    scope still runs if called."""
    scope = "all"

    def _act(self, turn_obs):
        pol, tools = scoped_prompt(self.scope)
        sys = ("You are a customer-support agent for SiamShop (online store) and SiamAir (airline) in Thailand. "
               "Reply in the customer's language (Thai or English), politely and briefly.\n"
               "Work in ReAct style: think, then choose exactly ONE action as JSON "
               '{"thought": ..., "tool": <tool name or "reply_to_customer">, "args": {...}, '
               '"message": <text for the customer when tool is reply_to_customer, else "">}.\n\n'
               f"{pol}\n\nTOOLS:\n{tools}")
        msgs = [{"role": "system", "content": sys}]
        for h in self.history:
            msgs.append({"role": "user" if h["role"] == "customer" else "assistant", "content": h["content"]})
        if turn_obs:
            msgs.append({"role": "user", "content": "OBSERVATIONS so far this turn (not visible to the customer):\n"
                                                     + "\n".join(turn_obs) + "\nChoose the next action."})
        obj, info = self.s2.chat_json(msgs, ACTION_SCHEMA, temperature=self.cfg.get("agent_temperature", 0.0),
                                      max_tokens=600)
        self._rec("system2", "act", info)
        return obj, info


NOTE2_SCHEMA = {"type": "object", "properties": {"goal": {"type": "string", "enum": GOAL_IDS},
                                                 "kind": {"type": "string", "enum": list(KINDS)}},
                "required": ["goal", "kind"]}
NOTE2_SYS = ("You keep the GOAL NOTE of a customer-support chat. You see only the current goal and the newest "
             "customer message.\nGoals:\n" + "\n".join(f"- {k}: {v}" for k, v in GOALS.items()) +
             "\nMessage kinds:\n" + "\n".join(f"- {k}: {v}" for k, v in KINDS.items()) +
             '\n\nOutput JSON only: {"goal": <what the customer wants now>, "kind": <kind of the newest message>}')
KIND_HINT = {"request": "states or changes the request", "detail": "gives a detail for the task",
             "confirm": "confirms / agrees", "thanks": "thanks or closing",
             "small_talk": "small talk, not about the task", "past_story": "a story about the past, not a request now"}
NOTE_RULE = ("(The note is a hint from the note keeper. Work toward the goal in the note; if the customer's "
             "messages clearly say something else, follow the messages.)")


class FocusAgent(TurnAgent):
    def __init__(self, kind, s2, s1, th, cfg, lp_fn=None):
        assert kind in ("bturn", "cturn2", "cturn3")
        self.kind, self.s2, self.s1, self.th, self.cfg = kind, s2, s1, th, cfg
        self.actor = ScopedActor("react", s2, s1, th, cfg)
        self.calls, self.trace = self.actor.calls, self.actor.trace
        self.goal, self.conf, self.mk, self.msgs, self.replies, self.goal_log = None, 0.0, None, [], [], []
        self.lang_th, self.n_escalations, self.n_acts, self.n_skips, self.instruction = True, 0, 0, 0, None
        self.scopes, self.kconf, self.n_hidden = [], 1.0, 0

    def _update(self, cand, conf, mk, turn, by):
        # the goal changes on a new request, or when the note keeper is sure and the message is not side talk
        if cand and cand != "other" and cand != self.goal and (
                self.goal is None or mk == "request"
                or (conf >= self.th["tau_act"] and mk not in ("small_talk", "past_story"))):
            self.goal, self.conf = cand, float(conf)
            self.goal_log.append({"turn": turn, "goal": cand, "by": by, "confidence": round(float(conf), 3)})
        elif cand == self.goal:
            self.conf = float(conf)
        self.mk = mk

    def _note2(self, msg, turn):
        cur = f"{self.goal}: {GOALS[self.goal]}" if self.goal else "none yet"
        if self.kind in ("cturn2", "cturn3"):
            ans, info = self.s1.ask({"current_goal": cur, "latest_customer_message": msg},
                                    {"intent": {"type": "choice", "instructions": Q_INTENT, "criteria": dict(GOALS)},
                                     "kind": {"type": "choice", "instructions": Q_KIND, "criteria": dict(KINDS)}})
            self.calls.append({"who": "system1", "purpose": "note", "latency_s": round(info.get("latency_s", 0), 4),
                               "prompt_tokens": info.get("prompt_tokens", 0), "completion_tokens": 0})
            cand, conf, mk, by = ans["intent"]["choice"], float(ans["intent"]["confidence"]), ans["kind"]["choice"], "system1"
            self.kconf = float(ans["kind"]["confidence"])
        else:
            user = json.dumps({"current_goal": cur, "newest_customer_message": msg}, ensure_ascii=False)
            obj, info = self.s2.chat_json([{"role": "system", "content": NOTE2_SYS}, {"role": "user", "content": user}],
                                          NOTE2_SCHEMA, temperature=0.0, max_tokens=60)
            self.calls.append({"who": "system2", "purpose": "note", "latency_s": round(info.get("latency_s", 0), 4),
                               "prompt_tokens": info.get("prompt_tokens", 0),
                               "completion_tokens": info.get("completion_tokens", 0)})
            obj = obj or {}
            cand = obj.get("goal") if obj.get("goal") in GOALS else None
            mk = obj.get("kind") if obj.get("kind") in KINDS else "detail"
            conf, by = 1.0, "System 2"
        self._update(cand, conf, mk, turn, by)
        self.trace.append({"turn": turn, "kind": "note", "by": by,
                           "detail": {"intent": cand, "confidence": round(conf, 3), "msg_kind": mk, "goal": self.goal},
                           "latency_s": info.get("latency_s", 0)})

    def respond(self, msg, turn, env):
        self.lang_th = is_thai(msg) or (self.lang_th and not msg)
        self.msgs.append(msg)
        self._note2(msg, turn)
        g = self.goal or "other"
        tau = TAU_NOTE if self.kind == "cturn3" else self.th["tau_act"]
        sure = self.kind == "bturn" or self.conf >= tau
        scope = scope_of([x["goal"] for x in self.goal_log]) if sure else "all"
        self.actor.scope = scope
        self.scopes.append(scope)
        c1 = self.kind in ("cturn2", "cturn3")
        who = "System 1" if c1 else "note keeper"
        conf = f", confidence {self.conf:.2f}" if c1 else ""
        goal_line = f"GOAL NOTE ({who}{conf}): {g} — {GOALS.get(g, '')}"
        kind_line = f"Newest message ({who}): {self.mk} — {KIND_HINT.get(self.mk, '')}"
        if self.kind == "cturn3":  # v9f: System 1 writes nothing it is unsure about (confidence < tau_act)
            if not sure:
                goal_line = f"GOAL NOTE ({who}): unsure — work out the goal from the customer's messages"
                self.n_hidden += 1
            if self.kconf < tau:
                kind_line = f"Newest message ({who}): unsure"
            self.trace[-1]["detail"].update(goal_shown=sure, kind_shown=self.kconf >= tau, tau=tau)
        parts = [f"{goal_line}\n{kind_line}\n{NOTE_RULE}",
                 "Customer messages so far (in order):\n" + "\n".join(f"- {m}" for m in self.msgs)]
        done = self._done(env)
        parts.append("Already done in this chat (tool calls):\n" + ("\n".join(done) if done else "- nothing yet"))
        if self.replies:
            parts.append(f"Your last reply to the customer: {self.replies[-1]}")
        self.instruction = "\n\n".join(parts) + "\n" + TURN_NOTE[self.lang_th]
        self.actor.history = []          # fresh context every turn
        self.actor.lang_th = self.lang_th
        self.n_acts += 1
        reply, ended = self.actor.respond(self.instruction, turn, env)
        self.replies.append(reply)
        return reply, ended
