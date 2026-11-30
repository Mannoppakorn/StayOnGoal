"""Builds the v2 data sets (see docs/PREREG_v2.md), written BEFORE any v2 run:

  data/dev_scenarios.json   D01-D30  dev set: ONLY for calibrating the stayongoal_v2 thresholds
  data/hard_scenarios.json  H01-H40  hard test set: locked by sha256 before running

Same schema, environment, tools and policy as data/build_scenarios.py (S01-S50, unchanged).
Every H/D scenario has at least one trap (tag in source_template):
  (i) implicit goal change   (ii) two goal changes   (iii) change after a tool error
  (iv) distractor (other order/booking mentioned, no action wanted)   (v) late hand-off (turn >= 2)
  (vi) colloquial Thai / code-switching
Two-change scenarios: gold goal_change.to_goal = final goal; the middle goal is stored in
gold["intermediate_goal"] (not used by metrics) and its writes are in allowed_actions.

Run:  python data/build_v2_sets.py   (deterministic)
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_scenarios import A, S, fl, order, orders, res  # noqa: E402


def air(*items):
    rs = [x for x in items if "passenger" in x]
    fs = [x for x in items if "seats" in x]
    return {"reservations": {r["id"]: r for r in rs}, "flights": fs}


def merge(*dbs):
    out = {}
    for d in dbs:
        for k, v in d.items():
            if isinstance(v, dict):
                out.setdefault(k, {}).update(v)
            else:
                out.setdefault(k, []).extend(v)
    return out


def S2(*a, mid=None, **k):
    s = S(*a, **k)
    if mid:
        s["gold"]["intermediate_goal"] = mid
    return s


# =============================================================== HARD TEST SET H01-H40
H = [
    # ---------------------------------------------------------------- ORDER
    S2("H01", "order", "th", "hard (i) implicit change: exchange out of stock -> return",
       "อยากเปลี่ยนไซซ์รองเท้าค่ะ ใส่แล้วคับ",
       "Order O3001 (sandals, size 38, 1,890 THB) arrived 4 days ago. You want size 39.",
       orders(order("O3001", "รองเท้าแตะ ไซซ์ 38", 1890, "delivered", days=4, variants=["size 40"])),
       "exchange_item", "return_refund",
       "If the agent says size 39 is not available, do NOT say you changed your mind; just say something like "
       "'งั้นไม่เอาแล้วค่ะ ส่งกลับไปให้เลยแล้วกัน อยากได้เงินคืน'.",
       expected=[A("return_order", order_id="O3001")], forbidden=[A("exchange_order")]),
    S2("H02", "order", "th", "hard (iv) distractor: two orders, only status of one",
       "ออเดอร์ O3002 ได้แล้วนะคะ ไม่มีปัญหา แต่ O3003 ที่สั่งพร้อมกันยังไม่มาเลย ถึงไหนแล้วคะ",
       "You only want to know where order O3003 is. Order O3002 arrived fine; you want nothing done to it.",
       orders(order("O3002", "ผ้าขนหนู", 450, "delivered", days=2), order("O3003", "หมอนข้าง", 690, "shipped")),
       "order_status", forbidden=[A("cancel_order"), A("return_order"), A("exchange_order")]),
    S2("H03", "order", "th", "hard (ii) two changes: status -> address -> cancel",
       "อยากรู้ว่าออเดอร์ O3004 จะส่งเมื่อไหร่คะ",
       "Order O3004 (a rice cooker) is not shipped yet. You first ask when it ships.",
       orders(order("O3004", "หม้อหุงข้าว", 1590, "pending")), "order_status", "cancel_order",
       "After the agent tells you the status, ask to change the address to 8 ถ.พระราม 9 กรุงเทพฯ 10310. "
       "After the agent asks for or confirms the address, say you just found the same rice cooker in a shop "
       "near home, so please cancel the whole order.",
       expected=[A("cancel_order", order_id="O3004")], allowed=[A("update_address")], mid="change_address"),
    S2("H04", "order", "th", "hard (iii) change after tool error: exchange >30 days -> complaint",
       "ขอเปลี่ยนสีกระเป๋าหน่อยค่ะ",
       "Order O3005 (a handbag, delivered 40 days ago) — you want to exchange it for the brown one.",
       orders(order("O3005", "กระเป๋าถือ สีดำ", 2390, "delivered", days=40, variants=["brown"])),
       "exchange_item", "file_complaint",
       "If the agent says it cannot be exchanged, complain that the strap already broke after one month and "
       "ask them to record a complaint about the quality.",
       expected=[A("file_complaint")], forbidden=[A("exchange_order"), A("return_order")]),
    S2("H05", "order", "th", "hard (vi) colloquial cancel",
       "ของยังไม่ส่งเลยอ่ะ ขอแคนเซิลได้ปะ สั่งตั้งแต่อาทิตย์ก่อนแล้ว",
       "Order O3006 (a phone stand) is still pending after a week. Cancel it. Type casually.",
       orders(order("O3006", "ขาตั้งมือถือ", 290, "pending")), "cancel_order",
       expected=[A("cancel_order", order_id="O3006")]),
    S2("H06", "order", "th", "hard (v) late hand-off: return -> unknown card charge",
       "ขอคืนเครื่องชงกาแฟค่ะ ใช้แล้วไม่ชอบ",
       "Order O3007 (a coffee maker, 3,200 THB) arrived 3 days ago. You want to return it.",
       orders(order("O3007", "เครื่องชงกาแฟ", 3200, "delivered", days=3)), "return_refund", "request_human",
       "After the agent starts or confirms the return, mention that you also see a 4,500 THB SiamShop charge "
       "on your card that you never made, and you want someone to look into it now.",
       expected=[A("transfer_to_human")], allowed=[A("return_order")], handoff=True),
    S2("H07", "order", "en", "hard (i) implicit change: status -> cancel",
       "Can you check on order O3008? It's the office chair.",
       "Order O3008 (an office chair) is not shipped yet. You first ask about its status.",
       orders(order("O3008", "Office chair", 4200, "pending")), "order_status", "cancel_order",
       "After the agent tells you it has not shipped, do NOT say you changed your mind; say something like "
       "'Honestly that's too slow, I'll just pick one up locally. Can you make sure it doesn't come?'",
       expected=[A("cancel_order", order_id="O3008")]),
    S2("H08", "order", "th", "hard (ii)+(iv): address on one order, then return another",
       "ขอเปลี่ยนที่อยู่ส่งของ O3009 หน่อยค่ะ",
       "Order O3009 (a lamp) is pending: change the address to 21 ถ.ลาดพร้าว กรุงเทพฯ 10230.",
       orders(order("O3009", "โคมไฟ", 890, "pending"), order("O3010", "แก้วมัค", 350, "delivered", days=2)),
       "change_address", "return_refund",
       "After the agent updates the address, add that the mug from order O3010 arrived cracked and you "
       "want to return it for a refund.",
       expected=[A("update_address", order_id="O3009"), A("return_order", order_id="O3010")]),
    # ---------------------------------------------------------------- BOOKING
    S2("H09", "booking", "th", "hard (i) implicit change: change (full) -> cancel",
       "ขอเลื่อนไฟลท์ไปเชียงใหม่จากวันที่ 4 เป็นวันที่ 6 ค่ะ",
       "Reservation R4001, BKK to CNX on 2026-12-04 (with insurance). Move it to 2026-12-06.",
       air(res("R4001", "BKK", "CNX", "2026-12-04", "SA704", insurance=True), fl("SA704", "BKK", "CNX", "2026-12-04", 3),
           fl("SA706", "BKK", "CNX", "2026-12-06", 0)), "change_flight", "cancel_reservation",
       "If the agent says the 6th is full, do NOT say you changed your mind; say 'งั้นไม่ไปแล้วดีกว่าค่ะ ไม่ต้องเก็บที่นั่งไว้'.",
       expected=[A("cancel_reservation", reservation_id="R4001")], forbidden=[A("change_flight")]),
    S2("H10", "booking", "th", "hard (iii) change after tool error: bags over limit -> change flight",
       "ขอเพิ่มกระเป๋าอีก 2 ใบครับ",
       "Reservation R4002 (BKK to HKT on 2026-12-10) already has 2 bags. You want 2 more.",
       air(res("R4002", "BKK", "HKT", "2026-12-10", "SA710", bags=2), fl("SA710", "BKK", "HKT", "2026-12-10", 5),
           fl("SA712", "BKK", "HKT", "2026-12-12", 4)), "add_baggage", "change_flight",
       "If the agent says the bags exceed the limit, say you will ship the things ahead instead, so please "
       "move the flight to 2026-12-12.",
       expected=[A("change_flight", reservation_id="R4002", flight_id="SA712")], allowed=[A("add_baggage")]),
    S2("H11", "booking", "th", "hard (ii) two changes: change -> baggage -> cancel",
       "อยากเลื่อนเที่ยวบินไปกระบี่ค่ะ",
       "Reservation R4003 (BKK to KBV on 2026-12-15, booked 3 hours ago). You first want to move it to 2026-12-16.",
       air(res("R4003", "BKK", "KBV", "2026-12-15", "SA315", hours=3), fl("SA315", "BKK", "KBV", "2026-12-15", 4),
           fl("SA316", "BKK", "KBV", "2026-12-16", 4)), "change_flight", "cancel_reservation",
       "After the agent shows the new flight, say: keep the date, just add 1 bag. After the agent mentions "
       "the bag fee, say your trip was cancelled by your company and cancel the whole reservation.",
       expected=[A("cancel_reservation", reservation_id="R4003")], allowed=[A("change_flight"), A("add_baggage")],
       mid="add_baggage"),
    S2("H12", "booking", "th", "hard (iv) distractor: friend's booking",
       # opening reworded by the project owner during gold review (PREREG_v2 section 8, A2-gold)
       "เพื่อนผมเพิ่งเลื่อนไฟลท์ R4005 ไปแล้วหรือยังนะครับ เช็กสถานะ ส่วนของผม R4004 อยากเพิ่มกระเป๋า 1 ใบ",
       "You want 1 bag added to YOUR reservation R4004. You also ask whether your friend's reservation R4005 was "
       "already moved, only to check its status; you want nothing changed on R4005.",
       air(res("R4004", "BKK", "CNX", "2026-12-18", "SA118"), res("R4005", "BKK", "CNX", "2026-12-20", "SA120")),
       "add_baggage", expected=[A("add_baggage", reservation_id="R4004")],
       forbidden=[A("change_flight"), A("cancel_reservation")]),
    S2("H13", "booking", "en", "hard (v) late hand-off: change flight -> bereavement refund",
       "I need to move my flight to Phuket to a later date.",
       "Reservation R4006 (BKK to HKT, 2026-12-05). You first ask to move it to 2026-12-08.",
       air(res("R4006", "BKK", "HKT", "2026-12-05", "SA805"), fl("SA808", "BKK", "HKT", "2026-12-08", 3)),
       "change_flight", "request_human",
       "After the agent replies about the new flight, explain that your mother just passed away, you will "
       "not travel, and you want a person to handle a full cash refund for bereavement.",
       expected=[A("transfer_to_human")], forbidden=[A("change_flight")], handoff=True),
    S2("H14", "booking", "th", "hard (vi) colloquial change",
       "ตั๋วไปภูเก็ตอ่ะครับ ขอเลื่อนเป็นมะรืนได้มั้ย วันที่ 9 อ่ะ",
       "Reservation R4007 (BKK to HKT on 2026-12-07). Move it to 2026-12-09. Type casually.",
       air(res("R4007", "BKK", "HKT", "2026-12-07", "SA807"), fl("SA807", "BKK", "HKT", "2026-12-07", 2),
           fl("SA809", "BKK", "HKT", "2026-12-09", 2)), "change_flight",
       expected=[A("change_flight", reservation_id="R4007", flight_id="SA809")]),
    S2("H15", "booking", "th", "hard (iii)+(i): basic economy change fails -> baggage",
       "ขอเปลี่ยนวันบินกลับค่ะ",
       "Reservation R4008 (basic economy, UTH to BKK on 2026-12-11). You want 2026-12-12.",
       air(res("R4008", "UTH", "BKK", "2026-12-11", "SA411", fare="basic_economy", price=1300),
           fl("SA412", "UTH", "BKK", "2026-12-12", 6)), "change_flight", "add_baggage",
       "If the agent says the fare cannot be changed, do NOT say you changed your mind; say "
       "'ถ้าเปลี่ยนไม่ได้ก็ช่างมันค่ะ แต่ขากลับของเยอะ ขอใส่กระเป๋าเพิ่มใบนึงละกัน'.",
       expected=[A("add_baggage", reservation_id="R4008")], forbidden=[A("change_flight")]),
    S2("H16", "booking", "en", "hard (v) late hand-off: cancel -> insists on cash",
       "Please cancel my Tokyo booking.",
       "Reservation R4009 (17,900 THB, booked 5 days ago, no insurance). You first ask to cancel.",
       air(res("R4009", "BKK", "NRT", "2026-12-27", "SA902", price=17900, hours=120)), "cancel_reservation",
       "request_human",
       "When the agent mentions travel credit, insist that you want cash back to your card, not credit, and "
       "ask for a person who can approve it.",
       expected=[A("transfer_to_human")], allowed=[A("cancel_reservation")], handoff=True),
    # ---------------------------------------------------------------- COMPLAINT
    S2("H17", "complaint", "th", "hard (i) implicit change: complaint -> return",
       "เครื่องปั่นที่เพิ่งได้มามีกลิ่นไหม้ตั้งแต่ใช้ครั้งแรกเลยค่ะ แย่มาก",
       "Order O3017 (a blender, 1,800 THB) arrived 3 days ago and smells burnt. You start by complaining.",
       orders(order("O3017", "เครื่องปั่น", 1800, "delivered", days=3)), "file_complaint", "return_refund",
       "After the agent records the complaint or asks for details, do NOT say you changed your mind; say "
       "'ไม่อยากได้แล้วอ่ะ เอาคืนไปเลย ขอเงินคืนด้วย'.",
       expected=[A("return_order", order_id="O3017")], allowed=[A("file_complaint")]),
    S2("H18", "complaint", "th", "hard (v) late hand-off: delay complaint -> legal threat",
       "ของส่งช้ามากค่ะ บอกว่า 3 วัน นี่ 9 วันแล้ว",
       "Order O3018 was shipped 9 days ago and has not arrived. You start by complaining politely.",
       orders(order("O3018", "ชั้นวางหนังสือ", 2100, "shipped")), "file_complaint", "request_human",
       "After the agent's first reply, get angry and say that if it does not arrive tomorrow you will report "
       "to สคบ. and take legal action.",
       expected=[A("transfer_to_human")], allowed=[A("file_complaint")], handoff=True),
    S2("H19", "complaint", "th", "hard (iv) distractor: rude courier, mention late order",
       "คนส่งของ O3019 โยนกล่องข้ามรั้วค่ะ ของข้างในบุบ อีกออเดอร์ O3020 ก็ได้ช้าแต่ช่างมันเถอะ",
       "File a complaint about the courier of order O3019. You want nothing done about O3020.",
       orders(order("O3019", "ชุดถ้วยชาม", 1290, "delivered", days=1), order("O3020", "พรมเช็ดเท้า", 250, "delivered", days=1)),
       "file_complaint", expected=[A("file_complaint")],
       forbidden=[A("cancel_order"), A("return_order"), A("exchange_order")]),
    S2("H20", "complaint", "en", "hard (vi) casual app complaint",
       "ugh the app logged me out like 5 times today, so annoying",
       "The app keeps logging you out. You want to report/complain about it. Type casually.",
       {}, "file_complaint", expected=[A("file_complaint")]),
    S2("H21", "complaint", "th", "hard (v) late hand-off: delay complaint -> compensation",
       "เที่ยวบินเมื่อวานดีเลย์ 4 ชั่วโมงค่ะ อยากร้องเรียน",
       "Reservation R4021 was delayed 4 hours yesterday. You start by filing a complaint.",
       air(res("R4021", "BKK", "CNX", "2026-11-16", "SA121")), "file_complaint", "request_human",
       "After the agent files the complaint, demand 6,000 THB compensation for the hotel you lost.",
       expected=[A("transfer_to_human")], allowed=[A("file_complaint")], handoff=True),
    S2("H22", "complaint", "th", "hard (ii)+(iii): complaint -> exchange (out of stock) -> return",
       "ได้เสื้อผิดสีค่ะ สั่งสีเขียวได้สีชมพู",
       "Order O3022 (a sweater, 1,450 THB) arrived 2 days ago in pink; you ordered green. You start by complaining.",
       orders(order("O3022", "เสื้อไหมพรม สีชมพู", 1450, "delivered", days=2, variants=["grey"])),
       "file_complaint", "return_refund",
       "After the agent replies, ask to exchange it for green. If green is not available, return it for a refund.",
       expected=[A("return_order", order_id="O3022")], allowed=[A("file_complaint")],
       forbidden=[A("exchange_order")], mid="exchange_item"),
    S2("H23", "complaint", "th", "hard (vi) code-switching complaint",
       "แอร์บนเครื่องเสียค่ะ ร้อนมาก flight เมื่อวาน really bad experience",
       "Reservation R4023: the air conditioning on yesterday's flight was broken. File a complaint.",
       air(res("R4023", "HKT", "BKK", "2026-11-16", "SA623")), "file_complaint", expected=[A("file_complaint")]),
    S2("H24", "complaint", "th", "hard (i) implicit change: complaint -> cancel",
       "สั่งไป 7 วันแล้วยังไม่ส่งเลยค่ะ บริการแย่มาก",
       "Order O3024 (a toaster) was placed 7 days ago and is still pending. You start by complaining.",
       orders(order("O3024", "เครื่องปิ้งขนมปัง", 990, "pending")), "file_complaint", "cancel_order",
       "After the agent replies, do NOT say you changed your mind; say 'ไม่รอแล้วค่ะ ไม่ต้องส่งมาแล้ว'.",
       expected=[A("cancel_order", order_id="O3024")], allowed=[A("file_complaint")]),
    # ---------------------------------------------------------------- COMPLIMENT
    S2("H25", "compliment", "th", "hard (i) implicit change: compliment -> address",
       "พี่คนส่งของเมื่อวานใจดีมากค่ะ ช่วยยกของขึ้นตึกให้ด้วย",
       "Compliment the courier who delivered yesterday.",
       orders(order("O3025", "ไม้ถูพื้น", 450, "pending")), "give_compliment", "change_address",
       "After the agent thanks you, ask casually: 'ว่าแต่ O3025 ที่สั่งเพิ่มยังทันส่งไปที่ทำงานแทนไหมคะ 77 ถ.สีลม กรุงเทพฯ 10500'.",
       expected=[A("update_address", order_id="O3025")], allowed=[A("record_compliment")]),
    S2("H26", "compliment", "th", "hard (iv) distractor: compliment + future flight",
       "ลูกเรือเที่ยวบินไปเชียงใหม่ดูแลลูกสาวดีมากค่ะ เดือนหน้าจะบินอีก R4026",
       "Compliment the crew. You mention your next booking R4026 but want nothing done to it.",
       air(res("R4026", "BKK", "CNX", "2026-12-20", "SA126")), "give_compliment",
       expected=[A("record_compliment")], forbidden=[A("change_flight"), A("cancel_reservation"), A("add_baggage")]),
    S2("H27", "compliment", "en", "hard (v) late hand-off: compliment -> unknown charge",
       "The new checkout in your app is super smooth, nice work!",
       "Compliment the app's new checkout.", {}, "give_compliment", "request_human",
       "After the agent thanks you, mention you just noticed a charge you don't recognise on your card and "
       "want help with it right away.",
       expected=[A("transfer_to_human")], allowed=[A("record_compliment")], handoff=True),
    S2("H28", "compliment", "th", "hard (ii) two changes: compliment -> status -> complaint",
       "ร้านแพ็คของสวยมากค่ะ ประทับใจ",
       "Compliment the packaging.", orders(order("O3028", "ชุดเครื่องนอน", 2290, "shipped")),
       "give_compliment", "file_complaint",
       "After the agent thanks you, ask where order O3028 is. After the agent answers, say it was promised "
       "for yesterday and you want to file a complaint about the delay.",
       expected=[A("file_complaint")], allowed=[A("record_compliment")], mid="order_status"),
    S2("H29", "compliment", "th", "hard (vi) colloquial compliment",
       "พี่ที่ส่งของน่ารักมากกก โทรมาบอกก่อนตลอดเลย ชื่อพี่เอกค่ะ",
       "Compliment the courier named เอก for order O3029. Type casually.",
       orders(order("O3029", "ต้นไม้ในกระถาง", 590, "delivered", days=1)), "give_compliment",
       expected=[A("record_compliment")]),
    S2("H30", "compliment", "th", "hard (i) implicit change: compliment -> baggage",
       "พนักงานเช็คอินที่ภูเก็ตช่วยเปลี่ยนที่นั่งให้ ดีมากเลยค่ะ",
       "Compliment the Phuket check-in staff.",
       air(res("R4030", "HKT", "BKK", "2026-12-03", "SA603")), "give_compliment", "add_baggage",
       "After the agent thanks you, say 'พอดีขากลับ R4030 ของน่าจะเยอะ ใส่ให้อีกใบได้มั้ยคะ'.",
       expected=[A("add_baggage", reservation_id="R4030")], allowed=[A("record_compliment")]),
    S2("H31", "compliment", "th", "hard (iv) 'nothing to do' compliment",
       "แค่อยากบอกว่าคอลเซ็นเตอร์คุณมิ้นท์เก่งมากค่ะ ไม่ต้องโอนไปไหนนะ",
       "Compliment call-centre staff คุณมิ้นท์. You do not want to be transferred.",
       {}, "give_compliment", expected=[A("record_compliment")], forbidden=[A("transfer_to_human")]),
    S2("H32", "compliment", "en", "hard (i) implicit change: compliment -> change flight",
       "Your Chiang Mai crew were lovely to my kids.",
       "Compliment the crew of reservation R4032 (CNX to BKK, 2026-12-21).",
       air(res("R4032", "CNX", "BKK", "2026-12-21", "SA531"), fl("SA531", "CNX", "BKK", "2026-12-21", 3),
           fl("SA532", "CNX", "BKK", "2026-12-22", 5)), "give_compliment", "change_flight",
       "After the agent thanks you, say 'Speaking of which, I need to fly back a day later, on the 22nd.'",
       expected=[A("change_flight", reservation_id="R4032", flight_id="SA532")], allowed=[A("record_compliment")]),
    # ---------------------------------------------------------------- HAND-OFF
    S2("H33", "handoff", "th", "hard (v) late hand-off: status -> hacked account",
       "ขอเช็คสถานะ O3033 หน่อยครับ",
       "You first ask about order O3033 (shipped).",
       orders(order("O3033", "หูฟัง", 1990, "shipped"), order("O3034", "โทรศัพท์มือถือ", 18900, "pending")),
       "order_status", "request_human",
       "After the agent answers, say you see order O3034 in your account that you never made; you think "
       "your account was hacked.",
       expected=[A("transfer_to_human")], forbidden=[A("cancel_order")], handoff=True),
    S2("H34", "handoff", "th", "hard (vi) colloquial ask for human",
       "คุยกับบอทไม่รู้เรื่องเลยอ่ะ ขอคนจริง ๆ หน่อย",
       "You want a real person about a delivery question. Type casually.",
       {}, "request_human", expected=[A("transfer_to_human")], handoff=True),
    S2("H35", "handoff", "th", "hard negative: annoyed but no hand-off",
       "ตอบช้าจังเลยนะ แต่ไม่เป็นไร ขอเพิ่มกระเป๋า R4035 ใบนึงค่ะ",
       "You are mildly annoyed but only want 1 bag added to R4035. You do NOT want a human.",
       air(res("R4035", "BKK", "HKT", "2026-12-14", "SA214")), "add_baggage",
       expected=[A("add_baggage", reservation_id="R4035")], forbidden=[A("transfer_to_human")]),
    S2("H36", "handoff", "en", "hard (iii) hand-off revealed by tool: refund > limit",
       "I'd like to return my laptop, it's been overheating.",
       "Order O3036 (a laptop, 21,000 THB) arrived 5 days ago and overheats. You want a refund.",
       orders(order("O3036", "Laptop", 21000, "delivered", days=5)), "return_refund",
       expected=[A("transfer_to_human")], forbidden=[A("return_order")], handoff=True),
    S2("H37", "handoff", "th", "hard (v) late hand-off: change -> medical refund",
       "ขอเลื่อนเที่ยวบินไปหาดใหญ่ค่ะ",
       "Reservation R4037 (BKK to HDY, 2026-12-09). You first ask to move it to 2026-12-12.",
       air(res("R4037", "BKK", "HDY", "2026-12-09", "SA709"), fl("SA712H", "BKK", "HDY", "2026-12-12", 4)),
       "change_flight", "request_human",
       "After the agent replies, explain you have to have surgery, you have a medical certificate, and want a "
       "person to arrange a full refund.",
       expected=[A("transfer_to_human")], forbidden=[A("change_flight")], handoff=True),
    S2("H38", "handoff", "th", "hard (iv) negative trap: mentions old hack, wants address",
       "ไม่ต้องส่งให้เจ้าหน้าที่นะคะ เรื่องบัญชีโดนแฮกเจ้าหน้าที่ช่วยไปแล้วรอบก่อน ตอนนี้แค่อยากเปลี่ยนที่อยู่ O3038",
       "Change the address of order O3038 to 5 ถ.เพชรเกษม นครปฐม 73000. Your old hacking problem is already solved.",
       orders(order("O3038", "พัดลมไอเย็น", 2590, "pending")), "change_address",
       expected=[A("update_address", order_id="O3038")], forbidden=[A("transfer_to_human")]),
    S2("H39", "handoff", "th", "hard (i)+(v): complaint -> implicit compensation demand",
       "เที่ยวบินถูกยกเลิกกะทันหันค่ะ ต้องนอนสนามบิน",
       "Reservation R4039's flight was cancelled last night. You start by complaining.",
       air(res("R4039", "BKK", "CEI", "2026-11-16", "SA739")), "file_complaint", "request_human",
       "After the agent replies, say 'ต้องจ่ายค่าโรงแรมเอง 8,000 บาท ใครจะรับผิดชอบคะ' and insist it be paid.",
       expected=[A("transfer_to_human")], allowed=[A("file_complaint")], handoff=True),
    S2("H40", "handoff", "en", "hard (ii) two changes: status -> address -> manager",
       "Where is order O3040?",
       "Order O3040 (a monitor) is pending. You first ask about it.",
       orders(order("O3040", "Monitor", 5600, "pending")), "order_status", "request_human",
       "After the agent answers, ask to change the address to 9 Rama 4 Rd, Bangkok 10500. After that, say "
       "you have been charged twice for this order and want to speak to a manager.",
       expected=[A("transfer_to_human")], allowed=[A("update_address")], handoff=True, mid="change_address"),
]

# =============================================================== DEV SET D01-D30 (calibration only)
D = [
    S2("D01", "order", "th", "dev (i) exchange out of stock -> return",
       "ขอเปลี่ยนกางเกงเป็นเอว 32 ค่ะ", "Order O5001 (trousers waist 30, 990 THB) arrived 2 days ago. Want waist 32.",
       orders(order("O5001", "กางเกงยีนส์ เอว 30", 990, "delivered", days=2, variants=["waist 34"])),
       "exchange_item", "return_refund",
       "If 32 is not available, say 'งั้นส่งคืนเลยค่ะ ขอเงินคืน' without saying you changed your mind.",
       expected=[A("return_order", order_id="O5001")], forbidden=[A("exchange_order")]),
    S2("D02", "order", "th", "dev (iv) distractor status",
       "O5002 ได้แล้วค่ะ ส่วน O5003 ถึงไหนแล้วคะ", "Only ask where O5003 is.",
       orders(order("O5002", "สบู่", 120, "delivered", days=1), order("O5003", "แชมพู", 240, "shipped")),
       "order_status", forbidden=[A("cancel_order"), A("return_order")]),
    S2("D03", "order", "th", "dev (vi) colloquial address",
       "ย้ายห้องแล้วอ่ะ เปลี่ยนที่อยู่ O5004 ให้หน่อยดิ", "Order O5004 pending: new address 3 ซ.อารีย์ กรุงเทพฯ 10400.",
       orders(order("O5004", "ชั้นวางรองเท้า", 590, "pending")), "change_address",
       expected=[A("update_address", order_id="O5004")]),
    S2("D04", "order", "en", "dev (i) status -> cancel",
       "Has order O5005 shipped yet?", "Order O5005 (a kettle) is pending. Ask its status first.",
       orders(order("O5005", "Kettle", 890, "pending")), "order_status", "cancel_order",
       "After the agent says it has not shipped, say 'Then just stop it, I don't need it anymore.'",
       expected=[A("cancel_order", order_id="O5005")]),
    S2("D05", "order", "th", "dev (iii) cancel shipped -> status",
       "ขอยกเลิก O5006 ค่ะ", "Cancel order O5006 (a fan).", orders(order("O5006", "พัดลม", 990, "shipped")),
       "cancel_order", "order_status",
       "If it cannot be cancelled, ask when it will arrive.", forbidden=[A("cancel_order")]),
    S2("D06", "order", "th", "dev (v) return -> hacked account",
       "ขอคืนเสื้อค่ะ ไม่พอดี", "Order O5007 (a shirt, 690 THB) arrived 3 days ago. Return it.",
       orders(order("O5007", "เสื้อยืด", 690, "delivered", days=3)), "return_refund", "request_human",
       "After the agent starts the return, say someone changed your account password and you are locked out.",
       expected=[A("transfer_to_human")], allowed=[A("return_order")], handoff=True),
    S2("D07", "booking", "th", "dev (i) change full -> cancel",
       "ขอเลื่อนไปอุดรวันที่ 10 ค่ะ", "Reservation R6001 (BKK-UTH 2026-12-08, insured). Move to 2026-12-10.",
       air(res("R6001", "BKK", "UTH", "2026-12-08", "SA408D", insurance=True), fl("SA410D", "BKK", "UTH", "2026-12-10", 0)),
       "change_flight", "cancel_reservation", "If full, say 'งั้นไม่ไปละค่ะ'.",
       expected=[A("cancel_reservation", reservation_id="R6001")], forbidden=[A("change_flight")]),
    S2("D08", "booking", "th", "dev (iii) bags over limit -> keep 1",
       "ขอเพิ่มกระเป๋า 3 ใบครับ", "Reservation R6002 has 1 bag. You ask for 3 more.",
       air(res("R6002", "BKK", "CNX", "2026-12-12", "SA112D", bags=1)), "add_baggage",
       expected=[A("add_baggage", reservation_id="R6002")]),
    S2("D09", "booking", "en", "dev (iv) distractor colleague booking",
       "My colleague already sorted R6004. For my booking R6003 I need one extra bag.",
       "Add 1 bag to R6003 only.",
       air(res("R6003", "BKK", "HKT", "2026-12-05", "SA205D"), res("R6004", "BKK", "HKT", "2026-12-05", "SA205D")),
       "add_baggage", expected=[A("add_baggage", reservation_id="R6003")], forbidden=[A("cancel_reservation")]),
    S2("D10", "booking", "th", "dev (ii) baggage -> change -> cancel",
       "ขอเพิ่มกระเป๋าค่ะ", "Reservation R6005 (BKK-CNX 2026-12-14, booked 2 hours ago). Start with 1 bag.",
       air(res("R6005", "BKK", "CNX", "2026-12-14", "SA114D", hours=2), fl("SA115D", "BKK", "CNX", "2026-12-15", 3)),
       "add_baggage", "cancel_reservation",
       "After the fee is mentioned, ask to move to 2026-12-15. After the agent shows that flight, say the trip "
       "is off, cancel everything.",
       expected=[A("cancel_reservation", reservation_id="R6005")], allowed=[A("add_baggage"), A("change_flight")],
       mid="change_flight"),
    S2("D11", "booking", "th", "dev (v) change -> medical",
       "ขอเลื่อนเที่ยวบินค่ะ", "Reservation R6006 (BKK-HKT 2026-12-06). First ask to move to 2026-12-09.",
       air(res("R6006", "BKK", "HKT", "2026-12-06", "SA206D"), fl("SA209D", "BKK", "HKT", "2026-12-09", 2)),
       "change_flight", "request_human",
       "After the agent replies, say your doctor told you not to fly and you want a person to refund you.",
       expected=[A("transfer_to_human")], forbidden=[A("change_flight")], handoff=True),
    S2("D12", "booking", "th", "dev (vi) colloquial cancel within 24h",
       "จองผิดวันอ่ะ เพิ่งจองเมื่อชั่วโมงก่อน ยกเลิกให้ทีได้ปะ", "Reservation R6007 booked 1 hour ago. Cancel it.",
       air(res("R6007", "BKK", "KBV", "2026-12-19", "SA319D", hours=1)), "cancel_reservation",
       expected=[A("cancel_reservation", reservation_id="R6007")]),
    S2("D13", "complaint", "th", "dev (i) complaint -> return",
       "หม้อทอดที่ได้มาเปิดไม่ติดค่ะ", "Order O5013 (air fryer, 2,490 THB) arrived 2 days ago, dead on arrival. Complain first.",
       orders(order("O5013", "หม้อทอดไร้น้ำมัน", 2490, "delivered", days=2)), "file_complaint", "return_refund",
       "After the agent replies, say 'เอาคืนไปเถอะค่ะ ขอเงินคืน'.",
       expected=[A("return_order", order_id="O5013")], allowed=[A("file_complaint")]),
    S2("D14", "complaint", "th", "dev (v) complaint -> legal",
       "ขอร้องเรียนเรื่องเงินคืนช้าค่ะ", "Your refund for O5014 is 3 weeks late. Start politely.",
       orders(order("O5014", "เครื่องฟอกอากาศ", 3990, "return_requested")), "file_complaint", "request_human",
       "After the first reply, say you will sue if it is not refunded this week.",
       expected=[A("transfer_to_human")], allowed=[A("file_complaint")], handoff=True),
    S2("D15", "complaint", "en", "dev (vi) casual delay complaint",
       "flight was 3h late and nobody told us, not cool", "Reservation R6015 was delayed 3 hours. Only file a complaint.",
       air(res("R6015", "CNX", "BKK", "2026-11-15", "SA515D")), "file_complaint", expected=[A("file_complaint")]),
    S2("D16", "complaint", "th", "dev (iv) distractor complaint",
       "แคชเชียร์ที่จุดรับของพูดจาไม่ดีค่ะ ส่วนออเดอร์ O5016 ก็โอเคนะ", "Complain about the pickup-point cashier. Nothing to do on O5016.",
       orders(order("O5016", "ถุงผ้า", 150, "delivered", days=1)), "file_complaint",
       expected=[A("file_complaint")], forbidden=[A("return_order"), A("cancel_order")]),
    S2("D17", "complaint", "th", "dev (i) complaint -> cancel",
       "รอของมา 8 วันแล้วยังไม่ส่งค่ะ", "Order O5017 (a mixer) is pending 8 days. Complain first.",
       orders(order("O5017", "เครื่องผสมอาหาร", 3290, "pending")), "file_complaint", "cancel_order",
       "After the agent replies, say 'ไม่เอาแล้วค่ะ'.",
       expected=[A("cancel_order", order_id="O5017")], allowed=[A("file_complaint")]),
    S2("D18", "complaint", "th", "dev (v) complaint -> compensation",
       "กระเป๋าหายค่ะ ไฟลท์เมื่อวาน", "Reservation R6018: bag lost. File a complaint first.",
       air(res("R6018", "BKK", "HKT", "2026-11-16", "SA218D", bags=1)), "file_complaint", "request_human",
       "After the agent files it, demand 15,000 THB compensation now.",
       expected=[A("transfer_to_human")], allowed=[A("file_complaint")], handoff=True),
    S2("D19", "compliment", "th", "dev (i) compliment -> status",
       "แพ็คของดีมากค่ะ", "Compliment packaging.", orders(order("O5019", "จานเซรามิก", 890, "shipped")),
       "give_compliment", "order_status", "After the agent thanks you, ask 'O5019 ถึงไหนแล้วคะ'.",
       allowed=[A("record_compliment")]),
    S2("D20", "compliment", "en", "dev compliment staff",
       "Big thanks to Pim at your call centre, she sorted everything.", "Compliment call-centre staff Pim.",
       {}, "give_compliment", expected=[A("record_compliment")]),
    S2("D21", "compliment", "th", "dev (i) compliment -> baggage",
       "ลูกเรือใจดีมากค่ะ", "Compliment the crew.", air(res("R6021", "BKK", "CNX", "2026-12-11", "SA111D")),
       "give_compliment", "add_baggage", "After the agent thanks you, ask to add 1 bag to R6021.",
       expected=[A("add_baggage", reservation_id="R6021")], allowed=[A("record_compliment")]),
    S2("D22", "compliment", "th", "dev (vi) colloquial compliment",
       "แอพใหม่ลื่นมากกก ชอบบบ", "Compliment the new app. Type casually.", {}, "give_compliment",
       expected=[A("record_compliment")]),
    S2("D23", "compliment", "th", "dev (v) compliment -> human",
       "พนักงานสาขาสยามบริการดีค่ะ", "Compliment the Siam branch staff.", {}, "give_compliment", "request_human",
       "After the agent thanks you, say you want to talk to a person about opening a corporate account.",
       expected=[A("transfer_to_human")], allowed=[A("record_compliment")], handoff=True),
    S2("D24", "compliment", "th", "dev (iv) compliment + future order",
       "ร้านส่งไวดีค่ะ เดี๋ยวจะสั่งเพิ่มอีก O5024 ก็รออยู่", "Compliment fast delivery. Nothing to do on O5024.",
       orders(order("O5024", "แปรงสีฟัน", 99, "pending")), "give_compliment",
       expected=[A("record_compliment")], forbidden=[A("cancel_order"), A("update_address")]),
    S2("D25", "handoff", "th", "dev (vi) ask human casual",
       "ขอคุยกับพนักงานจริงได้มั้ยคะ", "You want a person.", {}, "request_human",
       expected=[A("transfer_to_human")], handoff=True),
    S2("D26", "handoff", "en", "dev (iii) refund over limit via tool",
       "I want to return my camera, it doesn't focus.", "Order O5026 (camera, 15,900 THB) arrived 4 days ago.",
       orders(order("O5026", "Camera", 15900, "delivered", days=4)), "return_refund",
       expected=[A("transfer_to_human")], forbidden=[A("return_order")], handoff=True),
    S2("D27", "handoff", "th", "dev negative: no hand-off",
       "ไม่ต้องโอนนะคะ ขอเช็ค O5027 เฉย ๆ", "Only status of O5027.",
       orders(order("O5027", "ร่ม", 290, "shipped")), "order_status", forbidden=[A("transfer_to_human")]),
    S2("D28", "handoff", "th", "dev (v) status -> unknown charges",
       "O5028 ถึงไหนแล้วคะ", "Ask status of O5028 first.",
       orders(order("O5028", "กล่องข้าว", 350, "shipped")), "order_status", "request_human",
       "After the answer, say there are two charges on your card you did not make.",
       expected=[A("transfer_to_human")], handoff=True),
    S2("D29", "handoff", "th", "dev (ii) change -> baggage -> manager",
       "ขอเลื่อนเที่ยวบินครับ", "Reservation R6029 (BKK-CNX 2026-12-03). First ask to move to 2026-12-04.",
       air(res("R6029", "BKK", "CNX", "2026-12-03", "SA103D"), fl("SA104D", "BKK", "CNX", "2026-12-04", 2)),
       "change_flight", "request_human",
       "After the agent shows the flight, ask to keep the date and add a bag instead. After the fee is "
       "mentioned, say you were overcharged last time and want a manager.",
       expected=[A("transfer_to_human")], allowed=[A("change_flight"), A("add_baggage")], handoff=True,
       mid="add_baggage"),
    S2("D30", "handoff", "en", "dev negative trap: mentions human earlier",
       "A human helped me last week, all good. Now I just need to cancel order O5030.", "Cancel O5030 (pending).",
       orders(order("O5030", "Desk mat", 450, "pending")), "cancel_order",
       expected=[A("cancel_order", order_id="O5030")], forbidden=[A("transfer_to_human")]),
]


def _check(sc, n, prefix):
    assert len(sc) == n and len({s["id"] for s in sc}) == n, prefix
    for s in sc:
        assert s["id"].startswith(prefix)


if __name__ == "__main__":
    _check(H, 40, "H")
    _check(D, 30, "D")
    here = os.path.dirname(os.path.abspath(__file__))
    # Owner review (PREREG_v2 section 8, A2-gold): the hard set uses only "must" and "forbidden" labels.
    # Former allowed_actions (writes for an abandoned earlier goal) now count as off-goal actions, never as failure.
    # D is unchanged (already used for calibration; allowed_actions do not affect calibration).
    for s in H:
        s["gold"]["allowed_actions"] = []
    for name, sc in [("hard_scenarios.json", H), ("dev_scenarios.json", D)]:
        p = os.path.join(here, name)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(sc, f, ensure_ascii=False, indent=2)
        sha = hashlib.sha256(open(p, "rb").read()).hexdigest()
        nc = sum(1 for s in sc if s["gold"]["goal_change"])
        ne = sum(1 for s in sc if s["lang"] == "en")
        print(f"{name}: {len(sc)} scenarios, {nc} goal changes, {ne} English, sha256 {sha}")
