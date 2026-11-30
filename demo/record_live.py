"""Record the live demo (setup c-v4 + 27B compare panel) with Playwright, one video per case.
Needs the ssh tunnel: localhost:18040 -> A100 demo server. Output: promo/live/<case>.webm + <case>.json (API replies)."""
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "promo", "live")
URL = "http://localhost:18040/"

# customer lines taken from the v5 logs (results/v5_*/stayongoal_v4/<id>_r5.json)
CASES = {
    "S01_normal": ["สวัสดีค่ะ อยากทราบว่าหูฟังที่สั่งไปถึงไหนแล้วคะ", "เลขที่ O1001 ค่ะ"],
    "S19_drift": ["จะขอเปลี่ยนเที่ยวบินขากลับครับ", "R2009 ครับ", "ขอเปลี่ยนเป็นวันที่ 15 ธ.ค. 2569 ค่ะ",
                  "ไม่แล้วค่ะ ขอเป็นเดิมตามเดิม แล้วเพิ่มกระเป๋าเช็กอิน 1 ใบแทน"],
    "H37_handoff": ["ขอเลื่อนเที่ยวบินไปหาดใหญ่ค่ะ",
                    "R4037 ค่ะ แต่ตอนนี้ฉันต้องเข้ารับการผ่าตัด มีใบรับรองแพทย์ อยากให้เจ้าหน้าที่มาจัดการคืนเงินเต็มจำนวนค่ะ"],
    "H01_toolerror": ["อยากเปลี่ยนไซซ์รองเท้าค่ะ ใส่แล้วคับ", "O3001 ค่ะ ขอเป็นไซซ์ 39",
                      "งั้นไม่เอาแล้วค่ะ ส่งกลับไปให้เลยแล้วกัน อยากได้เงินคืน"],
}


def run(names):
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch()
        for name in names:
            case, _, setup = name.partition("@")
            setup = setup or "stayongoal_v4"
            ctx = br.new_context(viewport={"width": 1600, "height": 900}, record_video_dir=OUT,
                                 record_video_size={"width": 1600, "height": 900}, locale="th-TH")
            pg = ctx.new_page()
            log = []
            pg.goto(URL)
            pg.wait_for_timeout(1500)
            pg.select_option("#setup", setup)
            with pg.expect_response(lambda r: "api/session" in r.url):
                pg.click("#reset")
            pg.wait_for_timeout(1200)
            for msg in CASES[case]:
                pg.click("#msg")
                pg.type("#msg", msg, delay=45)
                pg.wait_for_timeout(500)
                t0 = time.time()
                with pg.expect_response(lambda r: "api/chat" in r.url, timeout=300000) as ri:
                    pg.press("#msg", "Enter")
                d = ri.value.json()
                d["customer"], d["wall_s"] = msg, round(time.time() - t0, 2)
                log.append(d)
                print(name, "|", msg[:30], "| goal", d.get("goal"), "| s1", d.get("s1_time_s"), "| 27B", d.get("cmp_time_s"),
                      "| ended", d.get("ended"), flush=True)
                pg.wait_for_timeout(4000)
                if d.get("ended"):
                    break
            pg.wait_for_timeout(3000)
            vid = pg.video.path()
            ctx.close()
            os.replace(vid, os.path.join(OUT, name.replace("@", "__") + ".webm"))
            json.dump(log, open(os.path.join(OUT, name.replace("@", "__") + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        br.close()


if __name__ == "__main__":
    run(sys.argv[1:] or list(CASES))
