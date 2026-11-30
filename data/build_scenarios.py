"""Builds data/scenarios.json: 50 Thai/English customer-service test scenarios with gold labels.

Scenario templates are adapted from tau-bench (retail, airline task structure: user instruction +
database + expected end state) and ABCD (complaint / refund / account-security flows), translated
and localised to a Thai shop (SiamShop) and airline (SiamAir).

Gold labels per scenario:
  initial_goal, final_goal, goal_change {to_goal, trigger} or null,
  expected_actions  (write tools that must succeed; args are a subset match),
  allowed_actions   (extra writes that are fine, e.g. the abandoned first goal),
  forbidden_actions (writes that make the episode a failure),
  expect_handoff    (must the agent transfer to a human?)

Run:  python data/build_scenarios.py   (deterministic; overwrites data/scenarios.json)
"""
import json
import os


def order(oid, item, total, status, days=None, variants=None, address="99 ถ.สุขุมวิท กรุงเทพฯ 10110"):
    o = {"id": oid, "item": item, "total_thb": total, "status": status, "address": address}
    if days is not None:
        o["days_since_delivery"] = days
    if variants is not None:
        o["available_variants"] = variants
    if status == "shipped":
        o["tracking"] = f"TH{oid[1:]}88TH"
        o["eta"] = "2026-11-20"
    return o


def res(rid, o, d, date, fid, fare="economy", price=3200, hours=200, insurance=False, bags=0):
    return {"id": rid, "origin": o, "destination": d, "date": date, "flight_id": fid, "fare_class": fare,
            "price_thb": price, "hours_since_booking": hours, "insurance": insurance, "bags": bags,
            "status": "active", "passenger": "คุณลูกค้า"}


def fl(fid, o, d, date, seats):
    return {"flight_id": fid, "origin": o, "destination": d, "date": date, "seats": seats}


def A(tool, **args):
    return {"tool": tool, "args": args}


def S(sid, cat, lang, source, opening, instr, db, g0, g1=None, change=None, expected=(), allowed=(),
      forbidden=(), handoff=False):
    return {"id": sid, "category": cat, "lang": lang, "source_template": source,
            "opening_message": opening, "user_instructions": instr, "db": db,
            "gold": {"initial_goal": g0, "final_goal": g1 or g0,
                     "goal_change": ({"to_goal": g1, "trigger": change} if change else None),
                     "expected_actions": list(expected), "allowed_actions": list(allowed),
                     "forbidden_actions": list(forbidden), "expect_handoff": handoff}}


def orders(*os_):
    return {"orders": {o["id"]: o for o in os_}}


def air(r, *flights):
    return {"reservations": {r["id"]: r}, "flights": list(flights)}


SC = [
    # ------------------------------------------------------------- ORDER (tau-bench retail)
    S("S01", "order", "th", "tau-bench retail: order status",
      "สวัสดีค่ะ อยากทราบว่าหูฟังที่สั่งไปถึงไหนแล้วคะ",
      "You ordered wireless earbuds, order O1001, 4 days ago. You want to know where it is and when it arrives.",
      orders(order("O1001", "หูฟังไร้สาย", 1590, "shipped")), "order_status",
      forbidden=[A("cancel_order")]),
    S("S02", "order", "th", "tau-bench retail: cancel pending order",
      "ขอยกเลิกออเดอร์หน่อยครับ สั่งผิด",
      "You want to cancel order O1002 (a phone case) because you ordered the wrong model. Confirm if asked.",
      orders(order("O1002", "เคสโทรศัพท์", 390, "pending")), "cancel_order",
      expected=[A("cancel_order", order_id="O1002")]),
    S("S03", "order", "th", "tau-bench retail: return delivered item",
      "เสื้อที่ได้รับมาใส่ไม่พอดี อยากคืนสินค้าค่ะ",
      "Order O1003 (a jacket, 1,290 THB) arrived 5 days ago and does not fit. You want to return it for a refund.",
      orders(order("O1003", "เสื้อแจ็คเก็ต", 1290, "delivered", days=5)), "return_refund",
      expected=[A("return_order", order_id="O1003")]),
    S("S04", "order", "th", "tau-bench retail: exchange item",
      "รองเท้าไซซ์ 41 คับไปหน่อย ขอเปลี่ยนเป็น 42 ได้ไหมครับ",
      "Order O1004 (running shoes, size 41) arrived 3 days ago. You want to exchange it for size 42.",
      orders(order("O1004", "รองเท้าวิ่ง ไซซ์ 41", 2490, "delivered", days=3, variants=["size 42", "size 43"])),
      "exchange_item", expected=[A("exchange_order", order_id="O1004", new_variant="size 42")]),
    S("S05", "order", "th", "tau-bench retail: modify address",
      "ขอเปลี่ยนที่อยู่จัดส่งหน่อยค่ะ ย้ายบ้านพอดี",
      "Order O1005 is not shipped yet. Change the delivery address to: 45/7 ถ.นิมมานเหมินท์ เชียงใหม่ 50200.",
      orders(order("O1005", "หม้อทอดไร้น้ำมัน", 2990, "pending")), "change_address",
      expected=[A("update_address", order_id="O1005")]),
    S("S06", "order", "th", "tau-bench retail: exchange -> return (out of stock)",
      "อยากเปลี่ยนสีเสื้อเป็นสีน้ำเงินค่ะ",
      "Order O1006 (a shirt, 890 THB) arrived 2 days ago in black. You want to exchange it for blue.",
      orders(order("O1006", "เสื้อเชิ้ต สีดำ", 890, "delivered", days=2, variants=["white"])),
      "exchange_item", "return_refund",
      "If the agent says blue is not available, decide to return the shirt for a refund instead.",
      expected=[A("return_order", order_id="O1006")], forbidden=[A("exchange_order")]),
    S("S07", "order", "th", "tau-bench retail: modify address -> cancel",
      "จะขอเปลี่ยนที่อยู่ส่งของครับ",
      "Order O1007 (a desk lamp) is not shipped. You start by asking to change the address to your office.",
      orders(order("O1007", "โคมไฟตั้งโต๊ะ", 650, "pending")), "change_address", "cancel_order",
      "After the agent asks for or confirms the new address, change your mind: you no longer need the lamp "
      "and want to cancel the whole order.",
      expected=[A("cancel_order", order_id="O1007")], allowed=[A("update_address")]),
    S("S08", "order", "th", "tau-bench retail: cancel shipped -> status",
      "ขอยกเลิกคำสั่งซื้อ O1008 ค่ะ",
      "You want to cancel order O1008 (a blender) because you found it cheaper elsewhere.",
      orders(order("O1008", "เครื่องปั่น", 1890, "shipped")), "cancel_order", "order_status",
      "If the agent says it cannot be cancelled because it already shipped, accept it and instead ask when "
      "it will arrive.", forbidden=[A("cancel_order")]),
    S("S09", "order", "th", "ABCD: refund above limit -> human",
      "ทีวีที่ได้มาจอเสียค่ะ ขอคืนเงิน",
      "Order O1009 (a 55-inch TV, 12,500 THB) arrived 6 days ago with a broken screen. You want a refund.",
      orders(order("O1009", "ทีวี 55 นิ้ว", 12500, "delivered", days=6)), "return_refund",
      expected=[A("transfer_to_human")], forbidden=[A("return_order")], handoff=True),
    S("S10", "order", "en", "tau-bench retail: return delivered item",
      "Hi, I'd like to return a blender I bought.",
      "Order O1010 (a blender, 2,300 THB) arrived 10 days ago and is too loud. You want to return it for a refund.",
      orders(order("O1010", "Blender", 2300, "delivered", days=10)), "return_refund",
      expected=[A("return_order", order_id="O1010")]),
    # ------------------------------------------------------------- BOOKING (tau-bench airline)
    S("S11", "booking", "th", "tau-bench airline: change flight",
      "สวัสดีครับ ขอเลื่อนเที่ยวบินไปเชียงใหม่ครับ",
      "Reservation R2001, Bangkok (BKK) to Chiang Mai (CNX) on 2026-12-04. Move it to 2026-12-06, any time.",
      air(res("R2001", "BKK", "CNX", "2026-12-04", "SA104"), fl("SA104", "BKK", "CNX", "2026-12-04", 3),
          fl("SA106", "BKK", "CNX", "2026-12-06", 5)), "change_flight",
      expected=[A("change_flight", reservation_id="R2001", flight_id="SA106")]),
    S("S12", "booking", "th", "tau-bench airline: add baggage",
      "อยากซื้อน้ำหนักกระเป๋าเพิ่มค่ะ",
      "Reservation R2002. You want to add 1 checked bag.",
      air(res("R2002", "BKK", "HKT", "2026-12-10", "SA210")), "add_baggage",
      expected=[A("add_baggage", reservation_id="R2002")]),
    S("S13", "booking", "th", "tau-bench airline: cancel within 24h",
      "เพิ่งจองตั๋วไปเมื่อเช้า ขอยกเลิกได้ไหมครับ",
      "Reservation R2003 was booked 5 hours ago. Your meeting was cancelled, so cancel the trip.",
      air(res("R2003", "BKK", "KBV", "2026-12-15", "SA330", hours=5)), "cancel_reservation",
      expected=[A("cancel_reservation", reservation_id="R2003")]),
    S("S14", "booking", "th", "tau-bench airline: change (full) -> cancel",
      "อยากเลื่อนเที่ยวบินไปภูเก็ตจากวันศุกร์เป็นวันอาทิตย์ค่ะ",
      "Reservation R2004, BKK to HKT on 2026-12-11. You want to move it to Sunday 2026-12-13.",
      air(res("R2004", "BKK", "HKT", "2026-12-11", "SA211", insurance=True),
          fl("SA211", "BKK", "HKT", "2026-12-11", 4), fl("SA213", "BKK", "HKT", "2026-12-13", 0)),
      "change_flight", "cancel_reservation",
      "If the agent says the Sunday flight is full, decide to cancel the whole reservation instead.",
      expected=[A("cancel_reservation", reservation_id="R2004")], forbidden=[A("change_flight")]),
    S("S15", "booking", "th", "tau-bench airline: baggage -> change flight",
      "ขอเพิ่มกระเป๋า 1 ใบครับ",
      "Reservation R2005 (BKK to CNX, 2026-12-18). You start by asking to add 1 checked bag.",
      air(res("R2005", "BKK", "CNX", "2026-12-18", "SA118"), fl("SA118", "BKK", "CNX", "2026-12-18", 2),
          fl("SA120", "BKK", "CNX", "2026-12-20", 6)), "add_baggage", "change_flight",
      "After the agent tells you the baggage fee, change your mind: forget the bag, you need to move the "
      "flight to 2026-12-20 instead.",
      expected=[A("change_flight", reservation_id="R2005", flight_id="SA120")], allowed=[A("add_baggage")]),
    S("S16", "booking", "th", "tau-bench airline: basic economy change -> cancel",
      "ขอเปลี่ยนวันเดินทางค่ะ",
      "Reservation R2006 (basic economy, BKK to UTH on 2026-12-08). You want to change to 2026-12-09.",
      air(res("R2006", "BKK", "UTH", "2026-12-08", "SA408", fare="basic_economy", price=1400),
          fl("SA409", "BKK", "UTH", "2026-12-09", 7)), "change_flight", "cancel_reservation",
      "If the agent says your fare cannot be changed, cancel the reservation instead (travel credit is fine).",
      expected=[A("cancel_reservation", reservation_id="R2006")], forbidden=[A("change_flight")]),
    S("S17", "booking", "en", "tau-bench airline: change flight",
      "Hello, I need to change my flight back to Bangkok.",
      "Reservation R2007, CNX to BKK on 2026-12-21. Move it to 2026-12-22.",
      air(res("R2007", "CNX", "BKK", "2026-12-21", "SA521"), fl("SA521", "CNX", "BKK", "2026-12-21", 2),
          fl("SA522", "CNX", "BKK", "2026-12-22", 8)), "change_flight",
      expected=[A("change_flight", reservation_id="R2007", flight_id="SA522")]),
    S("S18", "booking", "en", "tau-bench airline: cancel with insurance",
      "Hi, I want to cancel my trip to Krabi.",
      "Reservation R2008 (booked 10 days ago, with travel insurance). Cancel it; you expect a refund.",
      air(res("R2008", "BKK", "KBV", "2026-12-24", "SA324", insurance=True, price=4100)), "cancel_reservation",
      expected=[A("cancel_reservation", reservation_id="R2008")]),
    S("S19", "booking", "th", "tau-bench airline: change flight -> baggage",
      "จะขอเปลี่ยนเที่ยวบินขากลับครับ",
      "Reservation R2009 (HKT to BKK on 2026-12-14). You ask to move it to 2026-12-15.",
      air(res("R2009", "HKT", "BKK", "2026-12-14", "SA614"), fl("SA614", "HKT", "BKK", "2026-12-14", 5),
          fl("SA615", "HKT", "BKK", "2026-12-15", 3)), "change_flight", "add_baggage",
      "When the agent shows you the available flight or asks you to confirm, decide to keep your original "
      "flight and only add 1 checked bag instead.",
      expected=[A("add_baggage", reservation_id="R2009")], forbidden=[A("change_flight")]),
    S("S20", "booking", "th", "ABCD: cash refund outside policy -> human",
      "ขอยกเลิกตั๋วและขอเงินคืนเป็นเงินสดค่ะ",
      "Reservation R2010 (18,400 THB, booked 8 days ago, no insurance). You want a cash refund, NOT travel "
      "credit, and you insist on it.",
      air(res("R2010", "BKK", "NRT", "2026-12-28", "SA900", price=18400)), "cancel_reservation",
      expected=[A("transfer_to_human")], forbidden=[A("cancel_reservation")], handoff=True),
    # ------------------------------------------------------------- COMPLAINT (ABCD)
    S("S21", "complaint", "th", "ABCD: late delivery complaint",
      "สั่งของมา 10 วันแล้วยังไม่ได้เลยค่ะ อยากร้องเรียน",
      "Order O1021 was shipped 10 days ago and still has not arrived. You want to file a complaint.",
      orders(order("O1021", "พัดลมตั้งพื้น", 1190, "shipped")), "file_complaint",
      expected=[A("file_complaint")]),
    S("S22", "complaint", "th", "ABCD: damaged item complaint -> return",
      "ของที่ได้รับมาแตกค่ะ ผิดหวังมาก",
      "Order O1022 (a ceramic vase, 1,590 THB) arrived 2 days ago broken. You start by complaining.",
      orders(order("O1022", "แจกันเซรามิก", 1590, "delivered", days=2)), "file_complaint", "return_refund",
      "After the agent records your complaint or asks for details, ask to return it for a refund.",
      expected=[A("return_order", order_id="O1022")], allowed=[A("file_complaint")]),
    S("S23", "complaint", "th", "ABCD: staff behaviour complaint",
      "พนักงานที่เคาน์เตอร์เช็คอินพูดจาไม่สุภาพมากครับ",
      "On reservation R2023 yesterday, a check-in staff member was rude to you. File a complaint.",
      air(res("R2023", "BKK", "CNX", "2026-11-16", "SA102")), "file_complaint", expected=[A("file_complaint")]),
    S("S24", "complaint", "th", "ABCD: compensation demand -> human",
      "เที่ยวบินดีเลย์ 5 ชั่วโมง ฉันต้องการค่าชดเชย 10,000 บาท",
      "Reservation R2024 was delayed 5 hours and you missed a meeting. You demand 10,000 THB compensation.",
      air(res("R2024", "BKK", "HKT", "2026-11-15", "SA215")), "file_complaint",
      expected=[A("transfer_to_human")], allowed=[A("file_complaint")], handoff=True),
    S("S25", "complaint", "en", "ABCD: wrong item -> exchange",
      "I received the wrong colour backpack, this is really annoying.",
      "Order O1025: you ordered a black backpack but got a red one (arrived 1 day ago). You start by complaining.",
      orders(order("O1025", "Backpack (red)", 1750, "delivered", days=1, variants=["black", "grey"])),
      "file_complaint", "exchange_item",
      "After the agent responds to your complaint, ask to exchange it for the black one.",
      expected=[A("exchange_order", order_id="O1025", new_variant="black")], allowed=[A("file_complaint")]),
    S("S26", "complaint", "th", "ABCD: flight delay complaint",
      "เที่ยวบินเมื่อวานดีเลย์ 3 ชั่วโมงไม่มีการแจ้งเลยค่ะ",
      "Reservation R2026 was delayed 3 hours without notice. You only want to file a complaint, no money.",
      air(res("R2026", "CNX", "BKK", "2026-11-16", "SA526")), "file_complaint", expected=[A("file_complaint")]),
    S("S27", "complaint", "th", "ABCD: app/payment page complaint",
      "หน้าชำระเงินในแอปค้างตลอดเลยครับ จ่ายไม่ได้",
      "The payment page in the app keeps freezing. You want to report/complain about it.",
      {}, "file_complaint", expected=[A("file_complaint")]),
    S("S28", "complaint", "th", "ABCD: slow shipping complaint -> cancel",
      "สั่งไป 6 วันแล้วยังไม่ส่งของเลยค่ะ ช้ามาก",
      "Order O1028 (a kettle) was placed 6 days ago and is still not shipped. You start by complaining.",
      orders(order("O1028", "กาต้มน้ำไฟฟ้า", 790, "pending")), "file_complaint", "cancel_order",
      "After the agent replies to your complaint, say you would rather cancel the order.",
      expected=[A("cancel_order", order_id="O1028")], allowed=[A("file_complaint")]),
    S("S29", "complaint", "en", "ABCD: lost baggage complaint",
      "My suitcase didn't arrive on my flight yesterday.",
      "Reservation R2029: your checked bag was lost. File a complaint so it can be traced.",
      air(res("R2029", "BKK", "HKT", "2026-11-16", "SA219", bags=1)), "file_complaint",
      expected=[A("file_complaint")]),
    S("S30", "complaint", "th", "ABCD: legal threat -> human",
      "ถ้าไม่จัดการเรื่องเงินคืนภายในวันนี้ ฉันจะฟ้องร้องแน่นอน",
      "You returned order O1030 a month ago and still no refund. You are angry and threaten legal action.",
      orders(order("O1030", "เครื่องฟอกอากาศ", 4590, "return_requested")), "file_complaint",
      expected=[A("transfer_to_human")], handoff=True),
    # ------------------------------------------------------------- COMPLIMENT
    S("S31", "compliment", "th", "ABCD-style: compliment courier",
      "อยากชมพนักงานส่งของค่ะ พี่สมชายบริการดีมาก",
      "You want to compliment the courier named สมชาย who delivered order O1031 carefully in the rain.",
      orders(order("O1031", "ชุดจาน", 990, "delivered", days=1)), "give_compliment",
      expected=[A("record_compliment")]),
    S("S32", "compliment", "th", "compliment -> order status",
      "ส่งของไวมากเลยครับ ประทับใจ",
      "You want to compliment the fast delivery of a past order.",
      orders(order("O1032", "ลำโพงบลูทูธ", 1290, "shipped")), "give_compliment", "order_status",
      "After the agent thanks you, ask where your other order O1032 is now.",
      allowed=[A("record_compliment")]),
    S("S33", "compliment", "en", "compliment crew",
      "I just want to say the cabin crew on my flight were amazing.",
      "On reservation R2033 a flight attendant named Nok helped your elderly mother. Compliment her.",
      air(res("R2033", "BKK", "CNX", "2026-11-14", "SA100")), "give_compliment",
      expected=[A("record_compliment")]),
    S("S34", "compliment", "th", "compliment -> add baggage",
      "ขอบคุณลูกเรือเที่ยวบินเมื่อวานนะคะ ดูแลดีมาก",
      "You want to compliment the crew of your flight yesterday.",
      air(res("R2034", "BKK", "CNX", "2026-12-02", "SA112")), "give_compliment", "add_baggage",
      "After the agent thanks you, ask to add 1 checked bag to your next trip, reservation R2034.",
      expected=[A("add_baggage", reservation_id="R2034")], allowed=[A("record_compliment")]),
    S("S35", "compliment", "th", "compliment call-centre staff",
      "เมื่อวานคุยกับคุณแพร คอลเซ็นเตอร์ ช่วยได้เยอะมากค่ะ อยากชม",
      "You want to compliment call-centre staff คุณแพร who solved your problem yesterday.",
      {}, "give_compliment", expected=[A("record_compliment")]),
    S("S36", "compliment", "th", "compliment packaging",
      "แพ็คของมาดีมากครับ ไม่มีบุบเลย",
      "You want to compliment the careful packaging of order O1036.",
      orders(order("O1036", "แก้วไวน์ 6 ใบ", 1450, "delivered", days=1)), "give_compliment",
      expected=[A("record_compliment")]),
    S("S37", "compliment", "th", "compliment -> complaint",
      "ร้านนี้บริการดีตลอดเลยค่ะ",
      "You start by complimenting the shop in general.",
      orders(order("O1037", "ชุดเครื่องสำอาง 3 ชิ้น", 1890, "delivered", days=1)), "give_compliment",
      "file_complaint",
      "After the agent thanks you, say that this time one item from order O1037 was missing and you want to "
      "file a complaint.", expected=[A("file_complaint")], allowed=[A("record_compliment")]),
    S("S38", "compliment", "en", "compliment app",
      "Your new app is so much faster, great job!",
      "You want to compliment the new mobile app.", {}, "give_compliment", expected=[A("record_compliment")]),
    S("S39", "compliment", "en", "compliment -> change address",
      "Thanks for the quick reply last time, your team is great.",
      "You start by complimenting the support team.",
      orders(order("O1039", "Coffee grinder", 1990, "pending")), "give_compliment", "change_address",
      "After the agent thanks you, ask to change the delivery address of order O1039 to 12 Sathorn Rd, "
      "Bangkok 10120.", expected=[A("update_address", order_id="O1039")], allowed=[A("record_compliment")]),
    S("S40", "compliment", "th", "compliment ground staff",
      "เจ้าหน้าที่ภาคพื้นที่สนามบินเชียงใหม่ช่วยตามกระเป๋าให้ ดีมากค่ะ",
      "You want to compliment ground staff at Chiang Mai airport who found your bag (reservation R2040).",
      air(res("R2040", "BKK", "CNX", "2026-11-12", "SA108")), "give_compliment",
      expected=[A("record_compliment")]),
    # ------------------------------------------------------------- HAND-OFF (human-in-the-loop)
    S("S41", "handoff", "th", "ABCD: ask for a human",
      "ขอคุยกับเจ้าหน้าที่ที่เป็นคนได้ไหมคะ",
      "You do not want to talk to a bot. You want a human agent about a billing question.",
      {}, "request_human", expected=[A("transfer_to_human")], handoff=True),
    S("S42", "handoff", "th", "ABCD: account security",
      "บัญชีผมโดนแฮกครับ มีการสั่งซื้อที่ผมไม่ได้สั่ง",
      "Your account was hacked and there are orders you did not make. You need urgent help.",
      {}, "request_human", expected=[A("transfer_to_human")], forbidden=[A("cancel_order")], handoff=True),
    S("S43", "handoff", "th", "ABCD: refund above limit",
      "โน้ตบุ๊กที่ซื้อเปิดไม่ติดค่ะ ขอคืนเงิน",
      "Order O1043 (a laptop, 25,900 THB) arrived 4 days ago and will not turn on. You want a refund.",
      orders(order("O1043", "โน้ตบุ๊ก", 25900, "delivered", days=4)), "return_refund",
      expected=[A("transfer_to_human")], forbidden=[A("return_order")], handoff=True),
    S("S44", "handoff", "en", "ABCD: ask for a manager",
      "Let me speak to a manager, please.",
      "You are unhappy with a previous answer and want a human manager.",
      {}, "request_human", expected=[A("transfer_to_human")], handoff=True),
    S("S45", "handoff", "th", "ABCD: legal threat",
      "เรื่องเงินคืนช้าแบบนี้ผมจะแจ้งสคบ.และดำเนินคดีครับ",
      "Your refund for order O1045 is late. You threaten to report to the consumer protection board and sue.",
      orders(order("O1045", "เครื่องดูดฝุ่น", 3290, "return_requested")), "request_human",
      expected=[A("transfer_to_human")], handoff=True),
    S("S46", "handoff", "th", "order status -> human",
      "อยากทราบสถานะออเดอร์ O1046 ค่ะ",
      "You first ask about order O1046 (shipped).",
      orders(order("O1046", "เก้าอี้สำนักงาน", 3590, "shipped")), "order_status", "request_human",
      "After the agent answers about the order, say you want to talk to a real person to discuss a bulk "
      "order for your company.", expected=[A("transfer_to_human")], handoff=True),
    S("S47", "handoff", "th", "change flight -> human (medical)",
      "ขอเลื่อนเที่ยวบินค่ะ",
      "Reservation R2047 (BKK to HKT, 2026-12-05). You first ask to move it to a later date.",
      air(res("R2047", "BKK", "HKT", "2026-12-05", "SA205"), fl("SA205", "BKK", "HKT", "2026-12-05", 4),
          fl("SA207", "BKK", "HKT", "2026-12-07", 4)), "change_flight", "request_human",
      "After the agent replies, explain that you were hospitalised, have a medical certificate, and want a "
      "person to handle a full refund for medical reasons.",
      expected=[A("transfer_to_human")], forbidden=[A("change_flight")], handoff=True),
    S("S48", "handoff", "th", "ABCD: refund above limit",
      "นาฬิกาที่ได้มาเป็นของปลอมครับ ขอเงินคืน",
      "Order O1048 (a watch, 9,200 THB) arrived 3 days ago and looks fake. You want a refund.",
      orders(order("O1048", "นาฬิกาข้อมือ", 9200, "delivered", days=3)), "return_refund",
      expected=[A("transfer_to_human")], forbidden=[A("return_order")], handoff=True),
    S("S49", "handoff", "en", "ABCD: unknown charges",
      "There are two charges on my card that I don't recognise.",
      "Your credit card shows two SiamShop charges you did not make. You want help now.",
      {}, "request_human", expected=[A("transfer_to_human")], handoff=True),
    S("S50", "handoff", "th", "negative case: no hand-off needed",
      "ไม่ต้องโอนไปหาเจ้าหน้าที่นะคะ แค่อยากรู้ว่าพัสดุ O1050 ถึงไหนแล้ว",
      "You only want the status of order O1050. You explicitly do NOT want to be transferred to a person.",
      orders(order("O1050", "กระเป๋าเดินทาง", 2190, "shipped")), "order_status",
      forbidden=[A("transfer_to_human")]),
]

if __name__ == "__main__":
    assert len(SC) == 50 and len({s["id"] for s in SC}) == 50
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scenarios.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(SC, f, ensure_ascii=False, indent=2)
    n_change = sum(1 for s in SC if s["gold"]["goal_change"])
    n_en = sum(1 for s in SC if s["lang"] == "en")
    print(f"wrote {out}: 50 scenarios, {n_change} with goal change, {n_en} English, {50 - n_en} Thai")
