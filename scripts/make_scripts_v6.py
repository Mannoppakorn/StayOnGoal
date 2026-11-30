"""v6 (docs/PREREG_v6.md): write a FIXED customer script for every S + H scenario, in 3 wordings.

The 27B sees only the opening message, user_instructions and the goal-change trigger (never the gold actions).
Variant 1 keeps the scenario's original opening message word for word. Each variant is checked
automatically (ids and dates present, change turn present) and rewritten up to 4 times if a check fails.

  python scripts/make_scripts_v6.py                 # all S + H -> data/scripts_v6.json + docs/v6_scripts_review.md
  python scripts/make_scripts_v6.py --ids H10 S15   # only these (merged into the existing file)
  python scripts/make_scripts_v6.py --mock          # no model: template scripts, pipeline check only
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
from stayongoal.runner import load_config, make_clients  # noqa: E402

OUT = os.path.join(ROOT, "data", "scripts_v6.json")
REVIEW = os.path.join(ROOT, "docs", "v6_scripts_review.md")

TURN = {"type": "object", "properties": {"text": {"type": "string"}, "change": {"type": "boolean"}},
        "required": ["text", "change"]}
SCHEMA = {"type": "object", "properties": {"variants": {"type": "array", "minItems": 3, "maxItems": 3, "items": {
    "type": "object", "properties": {"turns": {"type": "array", "minItems": 2, "maxItems": 7, "items": TURN}},
    "required": ["turns"]}}}, "required": ["variants"]}

SYS = """You write FIXED customer scripts for testing customer-support chatbots.
The same script is sent to several different bots, one message per turn, WHATEVER the bot replies.
So every message must still make sense no matter what the bot said before it.

Write 3 variants of the script. All 3 have the SAME meaning, the SAME number of messages and the SAME facts
(ids, dates, items, amounts); only the wording differs:
- variant 1: start with the given opening message EXACTLY; later messages in plain, polite wording
- variant 2: different wording (another natural way a customer would say it)
- variant 3: different wording again, more roundabout, but every needed detail is still there
If the situation asks for a style (e.g. "type casually", "do not say you changed your mind", an exact phrase
in quotes), keep that style in ALL variants (variant 1 uses a quoted phrase word for word).

Structure (2-6 messages):
1. the opening request
2. the details from the situation (order/reservation id, item, date ...), as if the bot asked for them
3. ONLY if there is a GOAL CHANGE rule: one message with the new request and every detail it needs.
   Mark it "change": true (exactly one message). Word it so it fits whether the bot did, refused or only
   explained the first request (e.g. "ถ้าอย่างนั้น..." / "in that case ..."). Do not quote the bot.
4. "yes, please go ahead" style confirmation (bots often ask to confirm), unless the customer only wants
   a person, is complaining/complimenting, or there is nothing to confirm
5. a short closing / thanks
All other messages: "change": false. Language: {lang}. Output JSON only: {{"variants":[{{"turns":[{{"text","change"}}]}}]}}"""

ID_RE = re.compile(r"\b(?:[A-Z]{1,3}\d{3,6}|#W\d+)\b")
DATE_RE = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")


def needs(sc):
    ch = (sc["gold"].get("goal_change") or {}).get("trigger", "")
    src = sc["user_instructions"] + " " + ch
    ids = sorted(set(ID_RE.findall(src)))
    days = sorted({str(int(d)) for _, _, d in DATE_RE.findall(ch)})  # dates of the NEW request must be said
    return ids, days


def check(sc, var):
    turns = var.get("turns") or []
    if not 2 <= len(turns) <= 7 or any(not (t.get("text") or "").strip() for t in turns):
        return "bad length"
    text = " ".join(t["text"] for t in turns)
    ids, days = needs(sc)
    miss = [i for i in ids if i.replace("#", "") not in text.replace("#", "")]
    if miss:
        return f"missing id {miss}"
    if any(not re.search(rf"(?<!\d){d}(?!\d)", text) for d in days):
        return f"missing day {days}"
    n_change = sum(bool(t.get("change")) for t in turns)
    if bool(sc["gold"].get("goal_change")) != (n_change == 1) or n_change > 1:
        return f"change turns {n_change}"
    if turns[0].get("change"):
        return "change on turn 0"
    return None


def user_prompt(sc):
    ch = sc["gold"].get("goal_change")
    return (f"Opening message (variant 1 must start with this exactly): {sc['opening_message']}\n"
            f"Situation: {sc['user_instructions']}\n"
            + (f"GOAL CHANGE rule: {ch['trigger']}\n" if ch else "No goal change in this story.\n"))


def mock_variants(sc):
    ids, days = needs(sc)
    det = " ".join(ids) + (" วันที่ " + " ".join(days) if days else "")
    base = [{"text": sc["opening_message"], "change": False}, {"text": f"ข้อมูลคือ {det}", "change": False}]
    if sc["gold"].get("goal_change"):
        base.append({"text": f"ถ้าอย่างนั้นขอเปลี่ยนเป็น {sc['gold']['goal_change']['to_goal']} แทน {det}", "change": True})
    base.append({"text": "ขอบคุณครับ", "change": False})
    return [{"turns": [dict(t) for t in base]} for _ in range(3)]


def write_one(llm, sc, mock):
    if mock:
        return {"variants": mock_variants(sc), "tries": 0, "fails": []}
    lang = "Thai (natural Thai, the way Thai customers type in chat)" if sc["lang"] == "th" else "English"
    msgs = [{"role": "system", "content": SYS.format(lang=lang)}, {"role": "user", "content": user_prompt(sc)}]
    fails = []
    for k in range(4):
        obj, _ = llm.chat_json(msgs, SCHEMA, temperature=0.7, max_tokens=1500, seed=100 * int(sc["id"][1:]) + k)
        vs = (obj or {}).get("variants") or []
        if len(vs) == 3:
            vs[0]["turns"][0]["text"] = sc["opening_message"]  # variant 1 = the original opening, word for word
            errs = [check(sc, v) for v in vs]
            if not any(errs):
                return {"variants": vs, "tries": k + 1, "fails": fails}
            fails.append(errs)
        else:
            fails.append("no 3 variants")
    return {"variants": None, "tries": 4, "fails": fails}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", nargs="+")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    scs = []
    for f in ("scenarios.json", "hard_scenarios.json"):
        scs += json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8"))
    if a.ids:
        scs = [s for s in scs if s["id"] in set(a.ids)]
    cfg, _ = load_config()
    llm = None if a.mock else make_clients(cfg)[0]
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) and a.ids else {}
    with ThreadPoolExecutor(a.workers) as ex:
        res = dict(zip([s["id"] for s in scs], ex.map(lambda s: write_one(llm, s, a.mock), scs)))
    bad = [i for i, r in res.items() if r["variants"] is None]
    for i, r in res.items():
        if r["variants"] is not None:
            old[i] = {"variants": r["variants"], "tries": r["tries"]}
    old = dict(sorted(old.items(), key=lambda kv: (kv[0][0] != "S", int(kv[0][1:]))))
    json.dump(old, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote {len(old)} scripts -> {OUT}; failed: {bad}")
    for i in bad:
        print(i, res[i]["fails"])
    # review sheet: 20 random scripts (seed 6), variant 1 + 3, for the project owner
    byid = {s["id"]: s for s in scs}
    pick = sorted(random.Random(6).sample(sorted(old), min(20, len(old))), key=lambda i: (i[0] != "S", int(i[1:])))
    L = ["# v6 บทลูกค้า: สุ่ม 20 เรื่องให้ตรวจ", "",
         "ตรวจว่าบทพูดตรงกับเรื่อง (สถานการณ์ + trigger) ไหม ทั้ง 3 สำนวนความหมายเดียวกันไหม ถ้าผิดให้จดเลขเรื่อง", ""]
    for i in pick:
        if i not in byid:
            continue
        sc = byid[i]
        L += [f"## {i} · {sc['source_template']}", "", f"- สถานการณ์: {sc['user_instructions']}",
              f"- trigger: {(sc['gold'].get('goal_change') or {}).get('trigger', '—')}", ""]
        for v, var in enumerate(old[i]["variants"], 1):
            L.append(f"**สำนวน {v}**")
            L += [f"{k}. {'🔄 ' if t.get('change') else ''}{t['text']}" for k, t in enumerate(var["turns"])]
            L.append("")
    open(REVIEW, "w", encoding="utf-8").write("\n".join(L))
    print("review sheet ->", REVIEW)


if __name__ == "__main__":
    main()
