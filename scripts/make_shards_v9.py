"""v9 (docs/PREREG_v9.md): SHARDED customer scripts - the customer reveals the request piece by piece.

The 27B sees only the situation (user_instructions) and the goal-change trigger (never the gold actions).
Checks: the first message has no id/date, every needed id is in the script, change turns match the gold,
3-9 messages. Up to 4 tries per story.

  python scripts/make_shards_v9.py            # all S + H -> data/shards_v9.json + docs/v9_shards_review.md
  python scripts/make_shards_v9.py --mock     # no model, pipeline check only
"""
import argparse
import json
import os
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from make_scripts_v6 import needs  # noqa: E402
from stayongoal.runner import load_config, make_clients  # noqa: E402

OUT = os.path.join(ROOT, "data", "shards_v9.json")
REVIEW = os.path.join(ROOT, "docs", "v9_shards_review.md")

TURN = {"type": "object", "properties": {"text": {"type": "string"}, "change": {"type": "boolean"}},
        "required": ["text", "change"]}
SCHEMA = {"type": "object", "properties": {"turns": {"type": "array", "minItems": 3, "maxItems": 9, "items": TURN}},
          "required": ["turns"]}

SYS = """You write a FIXED customer script for testing customer-support chatbots.
The same script is sent to several bots, one message per turn, WHATEVER the bot replies,
so every message must make sense no matter what the bot said before it.

Real customers do not say everything at once. Write the script so the customer reveals the request
PIECE BY PIECE, like a real chat:
1. The first message says only roughly what they want. It must NOT contain any order/reservation id,
   date, flight number, amount or item detail.
2. Then ONE new piece of information per message (the id, the item, the date, the reason, ...),
   as if the bot had asked for it. Every detail from the situation must appear somewhere.
3. ONLY if there is a GOAL CHANGE rule: one message where the customer changes the request, marked
   "change": true (exactly one message is marked true, even if the rule describes more than one step).
   Word it so it fits whether the bot did, refused or only
   explained the first request (e.g. "ถ้าอย่างนั้น..." / "in that case ..."). Details the new request
   needs may come in that message or in the next one.
4. A "yes, please go ahead" style confirmation, unless the customer only wants a person, is complaining or
   complimenting, or there is nothing to confirm.
5. A short thanks.
Use only facts from the situation; do not invent new ones. If the situation asks for a style (casual,
an exact phrase in quotes, "do not say you changed your mind"), keep it.
3-9 messages. Language: {lang}. Output JSON only: {{"turns":[{{"text","change"}}]}}"""


def check(sc, turns):
    if not 3 <= len(turns) <= 9 or any(not (t.get("text") or "").strip() for t in turns):
        return "bad length"
    text = " ".join(t["text"] for t in turns)
    ids, days = needs(sc)
    miss = [i for i in ids if i.replace("#", "") not in text.replace("#", "")]
    if miss:
        return f"missing id {miss}"
    if any(not re.search(rf"(?<!\d){d}(?!\d)", text) for d in days):
        return f"missing day {days}"
    first = turns[0]["text"].replace("#", "")
    if any(i.replace("#", "") in first for i in ids) or re.search(r"\d", first):
        return "first message has an id/number"
    n_change = sum(bool(t.get("change")) for t in turns)
    if bool(sc["gold"].get("goal_change")) != (n_change == 1) or n_change > 1:
        return f"change turns {n_change}"
    if turns[0].get("change"):
        return "change on turn 0"
    return None


def user_prompt(sc):
    ch = sc["gold"].get("goal_change")
    return (f"Situation: {sc['user_instructions']}\n"
            f"(For reference, the customer originally opened with: {sc['opening_message']})\n"
            + (f"GOAL CHANGE rule: {ch['trigger']}\n" if ch else "No goal change in this story.\n"))


def mock_turns(sc):
    ids, days = needs(sc)
    t = [{"text": "สวัสดีค่ะ มีเรื่องอยากให้ช่วยหน่อยค่ะ" if sc["lang"] == "th" else "Hi, I need some help.", "change": False}]
    t += [{"text": f"เลขคือ {i}", "change": False} for i in ids] or [{"text": "รายละเอียดตามนั้นค่ะ", "change": False}]
    if sc["gold"].get("goal_change"):
        t.append({"text": f"ถ้าอย่างนั้นขอเปลี่ยนเป็น {sc['gold']['goal_change']['to_goal']} แทน " + " ".join(days), "change": True})
    t += [{"text": "ยืนยันค่ะ ทำได้เลย", "change": False}, {"text": "ขอบคุณค่ะ", "change": False}]
    return t


def write_one(llm, sc, mock):
    if mock:
        return {"turns": mock_turns(sc), "tries": 0, "fails": []}
    lang = "Thai (natural Thai, the way Thai customers type in chat)" if sc["lang"] == "th" else "English"
    msgs = [{"role": "system", "content": SYS.format(lang=lang)}, {"role": "user", "content": user_prompt(sc)}]
    fails = []
    for k in range(4):
        obj, _ = llm.chat_json(msgs, SCHEMA, temperature=0.7, max_tokens=1200, seed=900 + 10 * int(sc["id"][1:]) + k)
        turns = (obj or {}).get("turns") or []
        err = check(sc, turns) if turns else "no turns"
        if not err:
            return {"turns": turns, "tries": k + 1, "fails": fails}
        fails.append(err)
    return {"turns": None, "tries": 4, "fails": fails}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    scs = []
    for f in ("scenarios.json", "hard_scenarios.json"):
        scs += json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8"))
    cfg, _ = load_config()
    llm = None if a.mock else make_clients(cfg)[0]
    with ThreadPoolExecutor(a.workers) as ex:
        res = dict(zip([s["id"] for s in scs], ex.map(lambda s: write_one(llm, s, a.mock), scs)))
    out = {i: {"turns": r["turns"], "tries": r["tries"]} for i, r in res.items() if r["turns"]}
    bad = [i for i, r in res.items() if not r["turns"]]
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote {len(out)} sharded scripts -> {OUT}; failed: {bad}")
    for i in bad:
        print(i, res[i]["fails"])
    byid = {s["id"]: s for s in scs}
    pick = sorted(random.Random(9).sample(sorted(out), min(20, len(out))), key=lambda i: (i[0] != "S", int(i[1:])))
    L = ["# v9 บทลูกค้าแบบบอกทีละส่วน: สุ่ม 20 เรื่องให้ตรวจ", "",
         "ตรวจว่า (1) ข้อความแรกยังไม่บอกรายละเอียด (2) ข้อมูลครบและตรงกับสถานการณ์ (3) จุดเปลี่ยนใจ 🔄 ถูกที่", ""]
    for i in pick:
        sc = byid[i]
        L += [f"## {i} · {sc['source_template']}", "", f"- สถานการณ์: {sc['user_instructions']}",
              f"- trigger: {(sc['gold'].get('goal_change') or {}).get('trigger', '—')}", ""]
        L += [f"{k}. {'🔄 ' if t.get('change') else ''}{t['text']}" for k, t in enumerate(out[i]["turns"])]
        L.append("")
    open(REVIEW, "w", encoding="utf-8").write("\n".join(L))
    print("review sheet ->", REVIEW)


if __name__ == "__main__":
    main()
