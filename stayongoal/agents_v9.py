"""v9 (docs/PREREG_v9.md): note-keeping bots, as the project owner designed them.

  b      : the 27B keeps the note. Each turn: previous note + latest customer message -> new note
           {goal, request = ONE complete instruction}. No reply is generated during the chat.
  c      : System 1 keeps the note, no LLM during the chat. Each turn it picks the goal (1 of 12) and decides
           whether the message belongs to the task (yes/no); kept messages are joined at the end (CONCAT).
  cplus  : as c, but when System 1's goal confidence < tau_act the 27B picks the goal (one letter, v8 style).

At the end of the script, finish() hands the final note to the actor: the SAME ReAct agent as setup (a)
(stayongoal.agents.Agent("react"), same prompt, POLICY, tools), which sees only that one message.
"""
import json

from .agents import Agent, Q_INTENT, is_thai, short
from .goals import GOALS, GOAL_IDS

Q_REL = ("ข้อความล่าสุดของลูกค้ามีคำขอหรือรายละเอียดที่ต้องใช้ทำงานให้ลูกค้าหรือไม่ (เช่น สิ่งที่ต้องการ เลขออร์เดอร์/การจอง "
         "สินค้า วันที่ เหตุผล การยืนยัน การเปลี่ยนใจ การขอคุยกับคน) / Does the latest customer message contain a request "
         "or a detail needed to do the customer's task (what they want, an id, item, date, reason, a confirmation, "
         "a change of mind, asking for a person)?")

NOTE_SCHEMA = {"type": "object", "properties": {"goal": {"type": "string", "enum": GOAL_IDS},
                                                "request": {"type": "string"}},
               "required": ["goal", "request"]}
NOTE_SYS = ("You keep the NOTE of a customer-support chat. You never see the whole chat: only the previous note "
            "and the newest customer message. Update the note.\nGoals:\n"
            + "\n".join(f"- {k}: {v}" for k, v in GOALS.items()) +
            "\n\nOutput JSON only: {\"goal\": <goal id>, \"request\": <the customer's CURRENT request written as ONE "
            "complete instruction for the agent who will do the work later. Include every detail the customer has "
            "given that this request needs (order/reservation ids, items, dates, amounts, reasons, confirmations, "
            "a wish to talk to a person). If the customer changed their mind, describe the new request and keep the "
            "details it still needs. Leave out anything that is not part of the current request.>}")

ACK = {True: "รับทราบค่ะ", False: "Noted."}
END = {True: "(ลูกค้าพิมพ์จบแล้ว และจะไม่ตอบอะไรเพิ่ม ให้ทำตามคำขอด้วยเครื่องมือตามนโยบาย แล้ว reply_to_customer สรุปสิ่งที่ทำ)",
       False: "(The customer has finished typing and will not answer again. Do the request with the tools under the "
              "policy, then reply_to_customer with what you did.)"}


Q_KIND = "ข้อความล่าสุดของลูกค้าเป็นข้อความแบบไหน / What kind of message is the customer's latest message?"
KINDS = {"request": "บอกหรือเปลี่ยนสิ่งที่ต้องการให้ทำ (states or changes what they want done)",
         "detail": "ให้รายละเอียดของงาน เช่น เลขออร์เดอร์/การจอง สินค้า วันที่ เหตุผล (gives a detail: id, item, date, reason)",
         "confirm": "ยืนยัน ตกลง ให้ทำได้เลย (confirms / agrees / go ahead)",
         "thanks": "ขอบคุณ หรือปิดการสนทนา (thanks / closing)",
         "small_talk": "คุยเรื่องอื่น หรือขอให้รอ ไม่เกี่ยวกับงาน (small talk or asks to wait, not about the task)",
         "past_story": "เล่าเรื่องในอดีต ไม่ใช่คำขอตอนนี้ (a story about the past, not a request now)"}


class NoteAgent:
    """v9: b, c, cplus · v9b (PREREG_v9.md, v9b section): call, cfilt (System 1 goal note + message kind), aend (no note)."""

    def __init__(self, kind, s2, s1, th, cfg, lp_fn=None):
        assert kind in ("b", "c", "cplus", "call", "cfilt", "aend", "ball")
        self.kind, self.s2, self.s1, self.th, self.cfg, self.lp_fn = kind, s2, s1, th, cfg, lp_fn
        self.actor = Agent("react", s2, s1, th, cfg)
        self.calls, self.trace = self.actor.calls, self.actor.trace  # one list: note calls + actor calls
        self.goal, self.request, self.kept, self.goal_log = None, "", [], []
        self.lang_th, self.n_escalations, self.instruction = True, 0, None

    @property
    def loop_events(self):
        return self.actor.loop_events

    def _rec(self, who, purpose, info):
        self.calls.append({"who": who, "purpose": purpose, "latency_s": round(info.get("latency_s", 0), 4),
                           "prompt_tokens": info.get("prompt_tokens", 0),
                           "completion_tokens": info.get("completion_tokens", 0)})

    def _set_goal(self, turn, goal, by, conf):
        if goal and goal != self.goal:
            self.goal = goal
            self.goal_log.append({"turn": turn, "goal": goal, "by": by, "confidence": round(float(conf), 3)})

    # ------------------------------------------------------------ during the chat (no actor)
    def respond(self, msg, turn, env):
        self.lang_th = is_thai(msg) or (self.lang_th and not msg)
        if self.kind == "aend":
            self.kept.append(msg)
            return ACK[self.lang_th], False
        if self.kind in ("call", "cfilt"):
            state = {"current_goal": f"{self.goal}: {GOALS[self.goal]}" if self.goal else "none yet",
                     "latest_customer_message": msg}
            ans, info = self.s1.ask(state, {"intent": {"type": "choice", "instructions": Q_INTENT, "criteria": dict(GOALS)},
                                            "kind": {"type": "choice", "instructions": Q_KIND, "criteria": dict(KINDS)}})
            self._rec("system1", "note", info)
            cand, conf = ans["intent"]["choice"], ans["intent"]["confidence"]
            mk = ans["kind"]["choice"]
            if cand and cand != "other" and (self.goal is None or (mk == "request" and cand != self.goal)):
                self._set_goal(turn, cand, "system1", conf)
            keep = self.kind == "call" or mk not in ("small_talk", "past_story")
            if keep:
                self.kept.append(msg)
            self.trace.append({"turn": turn, "kind": "note", "by": "system1",
                               "detail": {"intent": cand, "confidence": round(conf, 3), "msg_kind": mk,
                                          "kind_conf": round(ans["kind"]["confidence"], 3), "kept": keep, "goal": self.goal},
                               "latency_s": info.get("latency_s", 0)})
            return ACK[self.lang_th], False
        if self.kind == "ball":
            self.kept.append(msg)
        if self.kind in ("b", "ball"):
            note = {"goal": self.goal or "none yet", "request": self.request or "(empty)"}
            user = json.dumps({"previous_note": note, "newest_customer_message": msg}, ensure_ascii=False)
            obj, info = self.s2.chat_json([{"role": "system", "content": NOTE_SYS}, {"role": "user", "content": user}],
                                          NOTE_SCHEMA, temperature=0.0, max_tokens=300)
            self._rec("system2", "note", info)
            obj = obj or {}
            if obj.get("goal") in GOALS:
                self._set_goal(turn, obj["goal"], "system2-note", 1.0)
            if obj.get("request"):
                self.request = obj["request"]
            self.trace.append({"turn": turn, "kind": "note", "by": "System 2",
                               "detail": {"goal": self.goal, "request": self.request}, "latency_s": info.get("latency_s", 0)})
        else:
            state = {"current_goal": f"{self.goal}: {GOALS[self.goal]}" if self.goal else "none yet",
                     "latest_customer_message": msg}
            ans, info = self.s1.ask(state, {"intent": {"type": "choice", "instructions": Q_INTENT, "criteria": dict(GOALS)},
                                            "relevant": {"type": "noul", "instructions": Q_REL}})
            self._rec("system1", "note", info)
            cand, conf = ans["intent"]["choice"], ans["intent"]["confidence"]
            p_rel = ans["relevant"]["yes"]
            by = "system1"
            if self.kind == "cplus" and conf < self.th["tau_act"]:
                text = f"Current goal: {state['current_goal']}\nLatest customer message: {msg}"
                r = self.lp_fn({"text": text, "options": GOALS, "instr": Q_INTENT})
                self._rec("system2", "escalation", {"latency_s": r["lat"], "prompt_tokens": r["tokens"]})
                self.n_escalations += 1
                if r.get("pred") in GOALS:
                    cand, conf, by = r["pred"], r["conf"], "system2-escalation"
            changed = False
            if cand and cand != "other":
                if self.goal is None or (cand != self.goal and p_rel >= 0.5):
                    changed = cand != self.goal
                    self._set_goal(turn, cand, by, conf)
            keep = p_rel >= 0.5 or changed
            if keep:
                self.kept.append(msg)
            self.trace.append({"turn": turn, "kind": "note", "by": by,
                               "detail": {"intent": cand, "confidence": round(conf, 3), "p_relevant": round(p_rel, 3),
                                          "kept": keep, "goal": self.goal}, "latency_s": info.get("latency_s", 0)})
        return ACK[self.lang_th], False

    # ------------------------------------------------------------ end of chat: one message to the actor
    def finish(self, turn, env):
        g = self.goal or "other"
        head = f"GOAL NOTE: {g} — {GOALS.get(g, '')}\n"
        if self.kind == "b":
            body = f"Customer request: {self.request}"
        elif self.kind == "ball":
            body = (f"Customer request (note): {self.request}\nCustomer messages (in order):\n"
                    + "\n".join(f"- {m}" for m in self.kept))
        elif self.kind == "aend":
            head, body = "", "Customer messages (in order):\n" + "\n".join(f"- {m}" for m in self.kept)
        else:
            body = "Customer messages kept by the note (in order):\n" + "\n".join(f"- {m}" for m in self.kept)
        self.instruction = head + body + "\n" + END[self.lang_th]
        self.actor.lang_th = self.lang_th
        return self.actor.respond(self.instruction, turn, env)


# ---------------------------------------------------------------- v9c: who decides WHEN to act
Q_READY = ("ตอนนี้ควรให้พนักงานลงมือทำตามคำขอของลูกค้าเลยหรือยัง (ดูข้อความที่ยังไม่ได้ทำทั้งหมด) / "
           "Should the agent act on the customer's request now (judging all messages not yet handled)?")
READY = {"ready": "ลูกค้าให้ข้อมูลที่ต้องใช้ครบและพร้อมให้ลงมือแล้ว เช่น ยืนยัน ตกลง หรือขอคุยกับคน "
                  "(the customer has given what is needed and is ready for the agent to act now)",
         "not_yet": "ลูกค้ายังให้ข้อมูลไม่ครบ ยังพูดไม่จบ หรือเป็นแค่คุยเล่น "
                    "(still giving details, not finished yet, or only small talk)"}


class GateAgent:
    """v9c (PREREG_v9.md, v9c section). bready: the 27B decides when to act · cready: System 1 · cpready: router.
    Pending customer messages are joined into ONE message for the actor (Agent "react") when the gate says ready."""

    def __init__(self, kind, s2, s1, th, cfg, lp_fn=None):
        assert kind in ("bready", "cready", "cpready")
        self.kind, self.s1, self.th, self.lp_fn = kind, s1, th, lp_fn
        self.actor = Agent("react", s2, s1, th, cfg)
        self.calls, self.trace = self.actor.calls, self.actor.trace
        self.pending, self.goal_log, self.n_acts, self.n_escalations = [], [], 0, 0
        self.lang_th, self.instruction = True, None

    @property
    def loop_events(self):
        return self.actor.loop_events

    def _lp(self, text):
        r = self.lp_fn({"text": text, "options": READY, "instr": Q_READY})
        self.calls.append({"who": "system2", "purpose": "gate", "latency_s": round(r["lat"], 4),
                           "prompt_tokens": r["tokens"], "completion_tokens": 0})
        return r.get("pred"), r.get("conf", 0.0)

    def respond(self, msg, turn, env):
        self.lang_th = is_thai(msg) or (self.lang_th and not msg)
        self.pending.append(msg)
        text = "Customer messages not yet handled (in order):\n" + "\n".join(f"- {m}" for m in self.pending)
        by = "System 1"
        if self.kind == "bready":
            pred, conf = self._lp(text)
            by = "System 2"
        else:
            ans, info = self.s1.ask({"messages_not_yet_handled": self.pending},
                                    {"ready": {"type": "choice", "instructions": Q_READY, "criteria": dict(READY)}})
            self.calls.append({"who": "system1", "purpose": "gate", "latency_s": round(info.get("latency_s", 0), 4),
                               "prompt_tokens": info.get("prompt_tokens", 0), "completion_tokens": 0})
            pred, conf = ans["ready"]["choice"], ans["ready"]["confidence"]
            if self.kind == "cpready" and conf < self.th["tau_act"]:
                pred, conf = self._lp(text)
                by = "System 2 (escalated)"
                self.n_escalations += 1
        ready = pred == "ready"
        self.trace.append({"turn": turn, "kind": "gate", "by": by,
                           "detail": {"decision": pred, "confidence": round(float(conf or 0), 3), "pending": len(self.pending)},
                           "latency_s": 0})
        if not ready:
            return ACK[self.lang_th], False
        bundle, self.pending = "\n".join(self.pending), []
        self.n_acts += 1
        self.instruction = bundle
        return self.actor.respond(bundle, turn, env)

    def finish(self, turn, env):  # the customer left; nothing is done for messages never acted on
        return ACK[self.lang_th], False


# ---------------------------------------------------------------- v9d: note + all messages, EVERY turn
SKIP_REPLY = {"small_talk": {True: "ได้เลยค่ะ ไม่รีบค่ะ พร้อมเมื่อไหร่บอกได้เลยนะคะ", False: "No problem, take your time."},
              "past_story": {True: "เข้าใจค่ะ ขอบคุณที่เล่าให้ฟังนะคะ", False: "I see, thank you for sharing."},
              "thanks": {True: "ยินดีค่ะ มีอะไรให้ช่วยเพิ่มบอกได้เลยนะคะ", False: "You're welcome. Anything else, just tell me."}}
TURN_NOTE = {True: "(ลูกค้าอาจยังพิมพ์ไม่จบ ถ้ายังขาดข้อมูลที่ต้องใช้ ให้ reply_to_customer ถามสิ่งที่ขาด "
                   "ลงมือด้วยเครื่องมือเมื่อมีข้อมูลพอตามนโยบาย และอย่าทำซ้ำสิ่งที่ทำไปแล้ว)",
             False: "(The customer may not have finished. If a needed detail is missing, reply_to_customer to ask for it; "
                    "act with the tools once you have what the policy needs, and do not repeat what was already done.)"}


class TurnAgent:
    """v9d (PREREG_v9.md, v9d section). Every turn the 27B actor (Agent "react", fresh context each turn) sees ONE
    message: [System 1 goal note + confidence (cturn only)] + all customer messages so far + what was already done.
      aturn : no note; the 27B is called at every customer message.
      cturn : System 1 goal note (as c-all) + message kind; on small_talk / past_story / thanks the 27B is NOT
              called this turn (fixed polite reply, 0 tokens); the message still stays in 'all messages'."""

    def __init__(self, kind, s2, s1, th, cfg, lp_fn=None):
        assert kind in ("aturn", "cturn")
        self.kind, self.s2, self.s1, self.th, self.cfg = kind, s2, s1, th, cfg
        self.actor = Agent("react", s2, s1, th, cfg)
        self.calls, self.trace = self.actor.calls, self.actor.trace
        self.goal, self.conf, self.msgs, self.replies, self.goal_log = None, 0.0, [], [], []
        self.lang_th, self.n_escalations, self.n_acts, self.n_skips, self.instruction = True, 0, 0, 0, None

    @property
    def loop_events(self):
        return self.actor.loop_events

    def _note(self, msg, turn):
        state = {"current_goal": f"{self.goal}: {GOALS[self.goal]}" if self.goal else "none yet",
                 "latest_customer_message": msg}
        ans, info = self.s1.ask(state, {"intent": {"type": "choice", "instructions": Q_INTENT, "criteria": dict(GOALS)},
                                        "kind": {"type": "choice", "instructions": Q_KIND, "criteria": dict(KINDS)}})
        self.calls.append({"who": "system1", "purpose": "note", "latency_s": round(info.get("latency_s", 0), 4),
                           "prompt_tokens": info.get("prompt_tokens", 0), "completion_tokens": 0})
        cand, conf, mk = ans["intent"]["choice"], ans["intent"]["confidence"], ans["kind"]["choice"]
        if cand and cand != "other" and (self.goal is None or (mk == "request" and cand != self.goal)):
            self.goal, self.conf = cand, float(conf)
            self.goal_log.append({"turn": turn, "goal": cand, "by": "system1", "confidence": round(float(conf), 3)})
        elif cand == self.goal:
            self.conf = float(conf)
        self.trace.append({"turn": turn, "kind": "note", "by": "system1",
                           "detail": {"intent": cand, "confidence": round(conf, 3), "msg_kind": mk, "goal": self.goal},
                           "latency_s": info.get("latency_s", 0)})
        return mk

    def _done(self, env):
        rows = [f"- {c['tool']}({json.dumps(c['args'], ensure_ascii=False)}) -> {short(c['result'])}"
                for c in env.calls]
        return rows[-8:]

    def respond(self, msg, turn, env):
        self.lang_th = is_thai(msg) or (self.lang_th and not msg)
        self.msgs.append(msg)
        mk = self._note(msg, turn) if self.kind == "cturn" else None
        if mk in SKIP_REPLY:
            self.n_skips += 1
            r = SKIP_REPLY[mk][self.lang_th]
            self.replies.append(r)
            return r, False
        parts = []
        if self.kind == "cturn":
            g = self.goal or "other"
            parts.append(f"GOAL NOTE (System 1, confidence {self.conf:.2f}): {g} — {GOALS.get(g, '')}")
        parts.append("Customer messages so far (in order):\n" + "\n".join(f"- {m}" for m in self.msgs))
        done = self._done(env)
        parts.append("Already done in this chat (tool calls):\n" + ("\n".join(done) if done else "- nothing yet"))
        if self.replies:
            parts.append(f"Your last reply to the customer: {self.replies[-1]}")
        self.instruction = "\n\n".join(parts) + "\n" + TURN_NOTE[self.lang_th]
        self.actor.history = []          # fresh context every turn: the message above is all it sees
        self.actor.lang_th = self.lang_th
        self.n_acts += 1
        reply, ended = self.actor.respond(self.instruction, turn, env)
        self.replies.append(reply)
        return reply, ended

    def finish(self, turn, env):  # real life: nobody knows the chat has ended -> nothing extra at the end
        return ACK[self.lang_th], False
