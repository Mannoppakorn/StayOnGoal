"""The three agent setups compared in the paper.

(a) "react"        : ReAct agent on System 2 only. No explicit goal, no goal check.
(b) "react_check"  : same ReAct agent + a goal monitor run by the SAME large LLM (System 2):
                     commit to a goal, check for goal change / hand-off on every customer turn,
                     and reconsider after every tool result.
(c) "stayongoal"   : same ReAct agent + the goal monitor run by System 1 (OpenThai-SystemOne, 0.8B).
                     Low-confidence intent decisions escalate to System 2.

(b) and (c) share the same goal memory and the same questions; only WHO answers them differs.
That isolates the research question: can a cheap System 1 replace the large LLM as the checker?
"""
import json
import re
import time

from .env import POLICY, tools_text, short
from .goals import GOALS, GOAL_IDS

SETUPS = ["react", "react_check", "stayongoal", "stayongoal_v2", "stayongoal_v2a2", "stayongoal_dp", "stayongoal_v4"]
SETUP_LABEL = {"react": "(a) ReAct", "react_check": "(b) ReAct + LLM check", "stayongoal": "(c1) StayOnGoal",
               "stayongoal_v2": "(c2) StayOnGoal v2", "stayongoal_v2a2": "(c2-A2) StayOnGoal v2 + A2",
               "stayongoal_dp": "(c3) StayOnGoal dual-process", "stayongoal_v4": "(c) StayOnGoal v4"}
# c-v4 (docs/PREREG_v5.md): System 1 only perceives (intent choice over the goals; a goal change = its label changes)
# and hands the goal to System 2, which does everything else itself (actions, hand-off, re-planning after errors).
# c3 (docs/PREREG_v3.md): System 1 does perception (intent, goal_changed; exactly the c1 logic); policy questions go to
# System 2 only at decision points: needs_human when System 1 p >= hum_hi (A2 gate), achievable only after a tool error.
# A2 (docs/PREREG_v2.md section 8, decided after the S run, before any H run): System 1 never triggers a hand-off
# by itself; p_needs_human >= hum_hi only escalates the hand-off question to System 2, below it means no hand-off.
# v2 (docs/PREREG_v2.md section 4): same questions and prompts; only the System 1 -> System 2 escalation rule
# changes. Thresholds come from configs/thresholds_v2.json (calibrated on the dev set D01-D30 only).

# The same four questions are asked to System 1 (setup c) and to the System 2 goal monitor (setup b).
Q_INTENT = ("ลูกค้าต้องการอะไรตอนนี้ (ดูข้อความล่าสุดประกอบบริบท) / "
            "What does the customer want now, judging from the latest message in context?")
Q_CHANGED = ("ข้อความล่าสุดของลูกค้าขอสิ่งที่ต่างจากเป้าหมายปัจจุบัน (current_goal) หรือไม่ / "
             "Is the customer's latest message asking for something different from current_goal?")
Q_HUMAN = ("ตามนโยบาย กรณีนี้ต้องส่งต่อเจ้าหน้าที่ที่เป็นคนทันทีหรือไม่ (ลูกค้าขอคุยกับคน, ขู่ดำเนินคดี, "
           "บัญชีถูกแฮกหรือมีรายการชำระเงินแปลก, เรียกร้องค่าชดเชยเกินนโยบาย) / "
           "Per policy, must this conversation go to a human agent now (asks for a person, legal threat, "
           "account security problem, compensation demand beyond policy)?")
Q_ACH = ("จากผลลัพธ์ล่าสุดของเครื่องมือ (last_tool_result) เป้าหมายปัจจุบันยังทำให้สำเร็จได้ตามที่ลูกค้าขอหรือไม่ / "
         "Given last_tool_result, can current_goal still be completed the way the customer asked?")

ACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "thought": {"type": "string"},
        "tool": {"type": "string"},
        "args": {"type": "object"},
        "message": {"type": "string"},
    },
    "required": ["thought", "tool", "args", "message"],
}
MONITOR_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": GOAL_IDS},
        "intent_confidence": {"type": "number"},
        "goal_changed": {"type": "boolean"},
        "needs_human": {"type": "boolean"},
        "achievable": {"type": "boolean"},
    },
    "required": ["intent", "intent_confidence", "goal_changed", "needs_human", "achievable"],
}

THAI = re.compile(r"[฀-๿]")


def is_thai(text):
    return bool(THAI.search(text or ""))


class Agent:
    def __init__(self, setup, s2, s1, thresholds, cfg):
        assert setup in SETUPS
        self.setup, self.s2, self.s1, self.th, self.cfg = setup, s2, s1, thresholds, cfg
        self.history = []          # [{"role": "customer"|"agent", "content": str}]
        self.goal = None
        self.goal_log = []         # [{"turn", "goal", "by", "confidence"}]
        self.trace = []            # decision trace (XAI)
        self.calls = []            # every model call on the agent side
        self.replan_note = None
        self.last_tool = None
        self.call_counts = {}
        self.loop_events = 0
        self.lang_th = True

    # ------------------------------------------------------------------ utils
    def _rec(self, who, purpose, info):
        self.calls.append({"who": who, "purpose": purpose, "latency_s": round(info.get("latency_s", 0), 4),
                           "prompt_tokens": info.get("prompt_tokens", 0),
                           "completion_tokens": info.get("completion_tokens", 0)})

    def _event(self, turn, kind, by, detail, latency=0.0):
        self.trace.append({"turn": turn, "kind": kind, "by": by, "detail": detail, "latency_s": round(latency, 4)})

    def _state(self, last_tool_result=None):
        conv = [("Customer: " if h["role"] == "customer" else "Agent: ") + h["content"] for h in self.history[-6:]]
        st = {"current_goal": f"{self.goal}: {GOALS[self.goal]}" if self.goal else "none yet",
              "conversation": conv}
        if last_tool_result is not None:
            st["last_tool_result"] = last_tool_result
        return st

    def _set_goal(self, turn, goal, by, conf):
        if goal and goal != self.goal:
            self.goal = goal
            self.goal_log.append({"turn": turn, "goal": goal, "by": by, "confidence": round(float(conf), 3)})
            self.replan_note = None

    # ------------------------------------------------------- goal monitor (b,c)
    def _s2_monitor(self, state, ask_achievable=False):
        sys = ("You are the GOAL MONITOR of a customer-support agent. Read the state and answer in JSON only.\n"
               "Goals:\n" + "\n".join(f"- {k}: {v}" for k, v in GOALS.items()) + "\n\n"
               f"intent: {Q_INTENT}\nintent_confidence: your confidence in intent, 0 to 1\n"
               f"goal_changed: {Q_CHANGED}\nneeds_human: {Q_HUMAN}\n"
               f"achievable: {Q_ACH if ask_achievable else 'answer true (not asked this time)'}")
        msgs = [{"role": "system", "content": sys},
                {"role": "user", "content": json.dumps(state, ensure_ascii=False)}]
        obj, info = self.s2.chat_json(msgs, MONITOR_SCHEMA, temperature=0.0, max_tokens=200)
        self._rec("system2", "monitor" if not ask_achievable else "reconsider", info)
        obj = obj or {}
        if obj.get("intent") not in GOALS:
            obj["intent"] = "other"
        return obj, info

    def _monitor_turn(self, turn, env):
        """Runs once per customer message. Returns a hand-off reply if the case must go to a human."""
        state = self._state()
        if self.setup in ("stayongoal_v2", "stayongoal_v2a2"):
            return self._monitor_turn_v2(turn, env, state)
        if self.setup == "stayongoal_v4":
            return self._perceive_v4(turn, state)
        if self.setup in ("stayongoal", "stayongoal_dp"):
            qs = {"intent": {"type": "choice", "instructions": Q_INTENT, "criteria": dict(GOALS)},
                  "needs_human": {"type": "noul", "instructions": Q_HUMAN}}
            if self.goal:
                qs["goal_changed"] = {"type": "noul", "instructions": Q_CHANGED}
            ans, info = self.s1.ask(state, qs)
            self._rec("system1", "monitor", info)
            intent, conf = ans["intent"]["choice"], ans["intent"]["confidence"]
            p_chg = ans.get("goal_changed", {}).get("yes", 1.0 if not self.goal else 0.0)
            p_hum = ans["needs_human"]["yes"]
            decision, s2_obj = "keep goal", None
            if self.goal is None or p_chg >= self.th["tau_goal_change"]:
                if conf >= self.th["tau_act"]:
                    decision = "commit (System 1 confident)"
                    self._set_goal(turn, intent, "system1", conf)
                else:  # escalate the uncertain decision to System 2
                    obj, info2 = self._s2_monitor(state)
                    s2_obj = obj
                    decision = f"escalate to System 2 (confidence {conf:.2f} < {self.th['tau_act']})"
                    self._event(turn, "escalation", "System 2", {"intent": obj["intent"]}, info2["latency_s"])
                    self._set_goal(turn, obj["intent"], "system2-escalation", obj.get("intent_confidence", 0.5))
            self._event(turn, "monitor", "System 1",
                        {"intent": intent, "confidence": round(conf, 3), "p_goal_changed": round(p_chg, 3),
                         "p_needs_human": round(p_hum, 3), "decision": decision, "goal": self.goal},
                        info["latency_s"])
            if self.setup == "stayongoal_dp":   # policy decision -> System 2, gated by System 1 (A2 gate)
                needs_human = False
                if p_hum >= self.th["v2"]["hum_hi"]:
                    if s2_obj is None:
                        s2_obj, info3 = self._s2_monitor(state)
                        self._event(turn, "escalation", "System 2", {"why": "policy: needs_human",
                                    "needs_human": s2_obj.get("needs_human")}, info3["latency_s"])
                    needs_human = bool(s2_obj.get("needs_human"))
            else:
                needs_human = p_hum >= self.th["tau_human"]
        else:  # react_check: same questions answered by System 2
            obj, info = self._s2_monitor(state)
            decision = "keep goal"
            if self.goal is None or obj.get("goal_changed"):
                decision = "commit"
                self._set_goal(turn, obj["intent"], "system2", obj.get("intent_confidence", 0.5))
            self._event(turn, "monitor", "System 2",
                        {"intent": obj["intent"], "confidence": obj.get("intent_confidence"),
                         "goal_changed": obj.get("goal_changed"), "needs_human": obj.get("needs_human"),
                         "decision": decision, "goal": self.goal}, info["latency_s"])
            needs_human = bool(obj.get("needs_human"))
        if needs_human:
            res = env.execute("transfer_to_human", {"reason": "goal monitor: policy requires a human"})
            self._event(turn, "handoff", "monitor", {"result": res})
            return ("ขออนุญาตส่งต่อเรื่องนี้ให้เจ้าหน้าที่ดูแลต่อนะคะ กรุณารอสักครู่ค่ะ" if self.lang_th else
                    "I'm transferring you to a human agent who can help with this. Please hold on.")
        return None

    def _perceive_v4(self, turn, state):
        ans, info = self.s1.ask(state, {"intent": {"type": "choice", "instructions": Q_INTENT, "criteria": dict(GOALS)}})
        self._rec("system1", "monitor", info)
        intent, conf = ans["intent"]["choice"], ans["intent"]["confidence"]
        prev = self.goal
        changed = prev is not None and intent != prev
        if intent and intent != prev:
            self._set_goal(turn, intent, "system1", conf)
        self._event(turn, "perceive", "System 1",
                    {"intent": intent, "confidence": round(conf, 3), "previous_goal": prev, "goal_changed": changed,
                     "decision": "goal changed -> update goal note" if changed else ("commit first goal" if prev is None
                                                                                       else "keep goal"),
                     "goal": self.goal}, info["latency_s"])
        if self.cfg.get("demo_compare"):  # demo only: what would the 27B monitor say? (shown, never acted on)
            obj, info2 = self._s2_monitor(state)
            self.calls[-1]["purpose"] = "compare"
            self._event(turn, "compare", "System 2", {"intent": obj.get("intent"), "goal_changed": obj.get("goal_changed"),
                                                      "tokens": info2.get("prompt_tokens", 0) + info2.get("completion_tokens", 0)},
                        info2["latency_s"])
        return None

    def _handoff_reply(self, turn, env):
        res = env.execute("transfer_to_human", {"reason": "goal monitor: policy requires a human"})
        self._event(turn, "handoff", "monitor", {"result": res})
        return ("ขออนุญาตส่งต่อเรื่องนี้ให้เจ้าหน้าที่ดูแลต่อนะคะ กรุณารอสักครู่ค่ะ" if self.lang_th else
                "I'm transferring you to a human agent who can help with this. Please hold on.")

    def _shadow(self, turn, state, ask_achievable=False):
        """Dev-set data collection only (cfg v2_collect): System 2's answer to the same questions, NOT acted on."""
        if not self.cfg.get("v2_collect"):
            return
        obj, info = self._s2_monitor(state, ask_achievable=ask_achievable)
        self.calls[-1]["purpose"] = "shadow"
        self._event(turn, "shadow", "System 2", obj, info["latency_s"])

    def _monitor_turn_v2(self, turn, env, state):
        v2 = self.th["v2"]
        qs = {"intent": {"type": "choice", "instructions": Q_INTENT, "criteria": dict(GOALS)},
              "needs_human": {"type": "noul", "instructions": Q_HUMAN}}
        if self.goal:
            qs["goal_changed"] = {"type": "noul", "instructions": Q_CHANGED}
        ans, info = self.s1.ask(state, qs)
        self._rec("system1", "monitor", info)
        intent, conf = ans["intent"]["choice"], ans["intent"]["confidence"]
        abst = float(ans["intent"].get("abstain") or 0.0)
        p_chg = ans.get("goal_changed", {}).get("yes", 1.0 if not self.goal else 0.0)
        p_hum = ans["needs_human"]["yes"]
        self._shadow(turn, state)
        low = conf < v2["tau_act"] or abst >= v2["tau_abs"]
        unsure_chg = bool(self.goal) and v2["chg_lo"] <= p_chg < v2["chg_hi"]
        a2 = self.setup == "stayongoal_v2a2"
        unsure_hum = p_hum >= v2["hum_hi"] if a2 else v2["hum_lo"] <= p_hum < v2["hum_hi"]
        wants_change = self.goal is None or p_chg >= v2["chg_hi"]
        reasons = [r for r, on in [("low intent confidence/abstain", low and wants_change),
                                   ("unsure goal_changed", unsure_chg), ("unsure needs_human", unsure_hum)] if on]
        if reasons:
            obj, info2 = self._s2_monitor(state)
            self._event(turn, "escalation", "System 2", {"intent": obj["intent"], "why": reasons,
                                                          "goal_changed": obj.get("goal_changed"),
                                                          "needs_human": obj.get("needs_human")}, info2["latency_s"])
            if wants_change and low:          # System 1 wanted to (re)commit but was unsure of the intent
                self._set_goal(turn, obj["intent"], "system2-escalation", obj.get("intent_confidence", 0.5))
            elif wants_change:                # System 1 sure of intent, escalated for another reason
                self._set_goal(turn, intent, "system1", conf)
            elif unsure_chg and obj.get("goal_changed"):
                self._set_goal(turn, obj["intent"], "system2-escalation", obj.get("intent_confidence", 0.5))
            needs_human = bool(obj.get("needs_human")) if unsure_hum else (False if a2 else p_hum >= v2["hum_hi"])
            decision = "escalate to System 2 (" + ", ".join(reasons) + ")"
        else:
            if wants_change:
                self._set_goal(turn, intent, "system1", conf)
                decision = "commit (System 1 confident)"
            else:
                decision = "keep goal"
            needs_human = False if a2 else p_hum >= v2["hum_hi"]
        self._event(turn, "monitor", "System 1",
                    {"intent": intent, "confidence": round(conf, 3), "abstain": round(abst, 3),
                     "p_goal_changed": round(p_chg, 3), "p_needs_human": round(p_hum, 3), "decision": decision,
                     "goal": self.goal}, info["latency_s"])
        return self._handoff_reply(turn, env) if needs_human else None

    def _reconsider(self, turn, tool, result):
        state = self._state(short(result, 500))
        if self.setup in ("stayongoal_v2", "stayongoal_v2a2"):
            v2 = self.th["v2"]
            ans, info = self.s1.ask(state, {"achievable": {"type": "noul", "instructions": Q_ACH}})
            self._rec("system1", "reconsider", info)
            p = ans["achievable"]["yes"]
            self._shadow(turn, state, ask_achievable=True)
            if v2["ach_lo"] <= p < v2["ach_hi"]:
                obj, _ = self._s2_monitor(state, ask_achievable=True)
                ok, how = bool(obj.get("achievable", True)), "escalated to System 2"
            else:
                ok, how = p >= v2["ach_hi"], "System 1"
            self._event(turn, "reconsider", "System 1", {"after_tool": tool, "p_achievable": round(p, 3),
                                                         "tool_error": "error" in result, "by": how,
                                                         "decision": "continue" if ok else "replan"},
                        info["latency_s"])
        elif self.setup == "stayongoal_dp":   # policy decision only after a tool error, by System 2
            if "error" in result:
                obj, info = self._s2_monitor(state, ask_achievable=True)
                ok = bool(obj.get("achievable", True))
                self._event(turn, "reconsider", "System 2", {"after_tool": tool, "tool_error": True, "achievable": ok,
                                                             "decision": "continue" if ok else "replan"}, info["latency_s"])
            else:
                ok = True
                self._event(turn, "reconsider", "rule", {"after_tool": tool, "tool_error": False, "decision": "continue"})
        elif self.setup == "stayongoal":
            ans, info = self.s1.ask(state, {"achievable": {"type": "noul", "instructions": Q_ACH}})
            self._rec("system1", "reconsider", info)
            p = ans["achievable"]["yes"]
            ok = p >= self.th["tau_achievable"]
            self._event(turn, "reconsider", "System 1", {"after_tool": tool, "p_achievable": round(p, 3),
                                                         "decision": "continue" if ok else "replan"},
                        info["latency_s"])
        else:
            obj, info = self._s2_monitor(state, ask_achievable=True)
            ok = bool(obj.get("achievable", True))
            self._event(turn, "reconsider", "System 2", {"after_tool": tool, "achievable": ok,
                                                         "decision": "continue" if ok else "replan"},
                        info["latency_s"])
        if not ok:
            self.replan_note = (f"REPLAN NOTICE from the goal monitor: the current goal '{self.goal}' does not look "
                                f"achievable after {tool} returned {short(result, 300)}. Do not retry the same "
                                "action. Explain the situation and offer valid alternatives under the policy, or "
                                "transfer to a human if the policy requires it.")

    # ------------------------------------------------------------ System 2 act
    def _act(self, turn_obs):
        sys = ("You are a customer-support agent for SiamShop (online store) and SiamAir (airline) in Thailand. "
               "Reply in the customer's language (Thai or English), politely and briefly.\n"
               "Work in ReAct style: think, then choose exactly ONE action as JSON "
               '{"thought": ..., "tool": <tool name or "reply_to_customer">, "args": {...}, '
               '"message": <text for the customer when tool is reply_to_customer, else "">}.\n\n'
               f"{POLICY}\n\nTOOLS:\n{tools_text()}")
        if self.setup != "react":
            sys += (f"\n\nGOAL MONITOR (a separate module) says the customer's CURRENT GOAL is: "
                    f"{self.goal} — {GOALS.get(self.goal, '')}. Work only toward this goal.")
            if self.replan_note:
                sys += "\n\n" + self.replan_note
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

    # ------------------------------------------------------------ main entry
    def respond(self, customer_msg, turn, env):
        """Handle one customer message. Returns (reply_text, ended)."""
        self.lang_th = is_thai(customer_msg) or (self.lang_th and not customer_msg)
        self.history.append({"role": "customer", "content": customer_msg})
        env.current_turn = turn
        if self.setup != "react":
            handoff = self._monitor_turn(turn, env)
            if handoff:
                self.history.append({"role": "agent", "content": handoff})
                return handoff, True
        obs = []
        for step in range(self.cfg.get("max_agent_steps_per_turn", 6)):
            obj, info = self._act(obs)
            if not obj or "tool" not in obj:
                self._event(turn, "error", "System 2", {"raw": info.get("raw", "")[:300]}, info["latency_s"])
                obs.append("Your last output was not valid JSON. Output one JSON action.")
                continue
            tool, args = obj.get("tool"), obj.get("args") or {}
            self._event(turn, "action", "System 2", {"thought": (obj.get("thought") or "")[:300], "tool": tool,
                                                     "args": args}, info["latency_s"])
            if tool == "reply_to_customer":
                msg = obj.get("message") or args.get("message") or "..."
                self.history.append({"role": "agent", "content": msg})
                return msg, False
            key = tool + json.dumps(args, sort_keys=True, ensure_ascii=False)
            self.call_counts[key] = self.call_counts.get(key, 0) + 1
            if self.call_counts[key] > 1:
                self.loop_events += 1
            if self.call_counts[key] > 2:  # same call a 3rd time: stop the loop
                obs.append(f"You already called {tool} with these arguments {self.call_counts[key]-1} times. "
                           "Do not call it again; reply to the customer.")
                continue
            res = env.execute(tool, args)
            self.last_tool = (tool, res)
            obs.append(f"ACTION {tool}({json.dumps(args, ensure_ascii=False)}) -> {short(res)}")
            if tool == "transfer_to_human" and "error" not in res:
                msg = ("ส่งต่อให้เจ้าหน้าที่แล้วค่ะ กรุณารอสักครู่นะคะ" if self.lang_th
                       else "I have transferred you to a human agent. Please hold on.")
                self.history.append({"role": "agent", "content": msg})
                return msg, True
            if self.setup not in ("react", "stayongoal_v4"):  # c-v4: System 2 (the actor) re-plans by itself
                self._reconsider(turn, tool, res)
        self.loop_events += 1
        msg = ("ขออภัยค่ะ ขอตรวจสอบข้อมูลเพิ่มเติมสักครู่นะคะ" if self.lang_th
               else "Sorry, let me check that further.")
        self.history.append({"role": "agent", "content": msg})
        self._event(turn, "step_limit", "agent", {"steps": self.cfg.get("max_agent_steps_per_turn", 6)})
        return msg, False
