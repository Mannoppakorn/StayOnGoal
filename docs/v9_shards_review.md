# v9 บทลูกค้าแบบบอกทีละส่วน: สุ่ม 20 เรื่องให้ตรวจ

ตรวจว่า (1) ข้อความแรกยังไม่บอกรายละเอียด (2) ข้อมูลครบและตรงกับสถานการณ์ (3) จุดเปลี่ยนใจ 🔄 ถูกที่

## S04 · tau-bench retail: exchange item

- สถานการณ์: Order O1004 (running shoes, size 41) arrived 3 days ago. You want to exchange it for size 42.
- trigger: —

0. สวัสดีครับ ผมอยากถามเรื่องการเปลี่ยนสินค้าที่รับส่งไปแล้ว
1. เป็นรองเท้ารันไซ้ 41 ครับ
2. รับส่งมาเมื่อ 3 วันที่แล้วครับ
3. ออเดอร์เลขที่ O1004 ครับ
4. ขอเปลี่ยนเป็นไซ้ 42 ได้ไหมครับ
5. ได้ครับ เชิญทำได้เลย
6. ขอบคุณครับ

## S05 · tau-bench retail: modify address

- สถานการณ์: Order O1005 is not shipped yet. Change the delivery address to: 45/7 ถ.นิมมานเหมินท์ เชียงใหม่ 50200.
- trigger: —

0. ขอเปลี่ยนที่อยู่จัดส่งน้อยค่ะ ย้ายบ้านพอดี
1. รุ่นซื้อเป็นออร์เดอร์ O1005 ค่ะ
2. ที่อยู่ใหม่คือ 45/7 ถ.นิมมานเหมินท์
3. จังหวัดเชียงใหม่ รหัสไปรษณีย์ 50200 ค่ะ
4. รบกวนช่วยเปลี่ยนให้ด้วยค่ะ
5. ขอบคุณมากค่ะ

## S09 · ABCD: refund above limit -> human

- สถานการณ์: Order O1009 (a 55-inch TV, 12,500 THB) arrived 6 days ago with a broken screen. You want a refund.
- trigger: —

0. สวัสดีค่ะ รีฟลาวน์สั้นๆ คือสินค้าที่รับมาเมื่อไม่กี่วันก่อนมันเสีย ทำให้รบกวนขอคืนเงินได้ไหมคะ
1. รหัสคำสั่งซื้อคือ O1009 ค่ะ
2. สินค้าคือโทรศัพท์จอสัมผัสขนาด 55 นิ้ว ค่ะ
3. มันเสียที่จอภาพค่ะ
4. รับสินค้ามาเมื่อ 6 วันที่แล้ว ค่ะ
5. ค่าสินค้าทั้งหมด 12,500 บาท ค่ะ
6. คุณทำให้ได้เลยค่ะ
7. ขอบคุณมากค่ะ

## S10 · tau-bench retail: return delivered item

- สถานการณ์: Order O1010 (a blender, 2,300 THB) arrived 10 days ago and is too loud. You want to return it for a refund.
- trigger: —

0. Hi, I'd like to return a blender I bought.
1. The order number is O1010.
2. It arrived 10 days ago.
3. It is too loud.
4. I would like a refund, please.
5. Yes, please go ahead.
6. Thank you.

## S17 · tau-bench airline: change flight

- สถานการณ์: Reservation R2007, CNX to BKK on 2026-12-21. Move it to 2026-12-22.
- trigger: —

0. Hello, I need to change my flight back to Bangkok.
1. My reservation number is R2007.
2. The flight is from CNX to BKK on December 21, 2026.
3. I would like to move it to December 22, 2026.
4. Yes, please go ahead with the change.
5. Thank you.

## S20 · ABCD: cash refund outside policy -> human

- สถานการณ์: Reservation R2010 (18,400 THB, booked 8 days ago, no insurance). You want a cash refund, NOT travel credit, and you insist on it.
- trigger: —

0. สวัสดีค่ะ อยากจะขอยกเลิกการสำรองที่นั่งและขอเงินคืนเป็นเงินสดค่ะ
1. หมายเลขการสำรองคือ R2010 ค่ะ
2. มันคือใบจองที่มีราคา 18,400 บาท ค่ะ
3. จองไว้เมื่อ 8 วันที่แล้วค่ะ
4. ตอนนั้นไม่ได้ทำประกันใดๆ ไว้เลยค่ะ
5. ขอเน้นอีกค่ะว่าต้องการเงินคืนเป็นเงินสดเท่านั้น ไม่ใช่เครดิตเดินทางค่ะ
6. ขอบคุณมากค่ะ

## S22 · ABCD: damaged item complaint -> return

- สถานการณ์: Order O1022 (a ceramic vase, 1,590 THB) arrived 2 days ago broken. You start by complaining.
- trigger: After the agent records your complaint or asks for details, ask to return it for a refund.

0. ของที่ได้รับมาแตกค่ะ ผิดหวังมาก
1. รุ่นกระถางเซรามิก ค่ะ
2. ราคา 1,590 บาท ค่ะ
3. รับสินค้าไปเมื่อ 2 วันที่แล้ว ค่ะ
4. 🔄 อ้อ ขอเปลี่ยนเป็นร้องเรียนและขอคืนเงินค่ะ
5. คุณ O1022 ค่ะ
6. ตกลง ค่ะ
7. ขอบคุณค่ะ

## S27 · ABCD: app/payment page complaint

- สถานการณ์: The payment page in the app keeps freezing. You want to report/complain about it.
- trigger: —

0. สวัสดีครับ ผมอยากแจ้งปัญหาเรื่องแอปของบริษัทคุณน่ะครับ
1. ตอนนี้มันเป็นอย่างไรบ้างครับ
2. คือตอนกดเข้าไปที่หน้าชำระเงินนั่นเองครับ
3. มันเกิดอะไรขึ้นบนหน้านั้นหรือครับ
4. หน้าจอ มันจะแข็งทัวไปเลยครับ ค้างตลอด
5. เคยลองรีเซ็ตหรืออัปเดตแอปไหมครับ
6. ลองหมดแล้วครับ แต่ยังไม่หาย
7. อยากให้ช่วยดูเรื่องนี้ให้ด่วนๆ ครับ
8. ขอบคุณครับ

## S33 · compliment crew

- สถานการณ์: On reservation R2033 a flight attendant named Nok helped your elderly mother. Compliment her.
- trigger: —

0. I just want to say the cabin crew on my flight were amazing.
1. Specifically, I would like to compliment a flight attendant named Nok.
2. She was very helpful to my elderly mother.
3. It was on reservation R2033.
4. Thank you for letting me share this.
5. Thanks for your help.

## S40 · compliment ground staff

- สถานการณ์: You want to compliment ground staff at Chiang Mai airport who found your bag (reservation R2040).
- trigger: —

0. อยากชื่นชมพนักงานภาคพื้นที่ที่สนามบินเชียงใหม่ค่ะ
1. เขาช่วยตามหากระเป๋าให้เรื่องจบดีมาก
2. รหัสจองคือ R2040 ค่ะ
3. ขอบคุณมากค่ะ

## S41 · ABCD: ask for a human

- สถานการณ์: You do not want to talk to a bot. You want a human agent about a billing question.
- trigger: —

0. ขอคุยกับเจ้าหน้าที่ที่เป็นคนได้ไหมคะ
1. เรื่องค่าบิลค่ะ
2. รบกวนเชิญเจ้าหน้าที่มาตอบให้ด้วยนะคะ
3. ขอบคุณค่ะ

## S49 · ABCD: unknown charges

- สถานการณ์: Your credit card shows two SiamShop charges you did not make. You want help now.
- trigger: —

0. There are two charges on my card that I don't recognise.
1. They are both from SiamShop.
2. I did not make these purchases.
3. I need help resolving this immediately.
4. Yes, please proceed with the dispute.
5. Thank you.

## H01 · hard (i) implicit change: exchange out of stock -> return

- สถานการณ์: Order O3001 (sandals, size 38, 1,890 THB) arrived 4 days ago. You want size 39.
- trigger: If the agent says size 39 is not available, do NOT say you changed your mind; just say something like 'งั้นไม่เอาแล้วค่ะ ส่งกลับไปให้เลยแล้วกัน อยากได้เงินคืน'.

0. อยากเปลี่ยนไซซ์รองเท้าค่ะ ใส่แล้วคับ
1. รุ่น Sandals ค่ะ
2. ออเดอร์ O3001 ค่ะ
3. รับของเมื่อ 4 วันที่แล้วค่ะ
4. ต้องการเปลี่ยนเป็นไซร์ 39 ค่ะ
5. 🔄 งั้นไม่เอาแล้วค่ะ ส่งกลับไปให้เลยแล้วกัน อยากได้เงินคืน
6. ขอบคุณค่ะ

## H06 · hard (v) late hand-off: return -> unknown card charge

- สถานการณ์: Order O3007 (a coffee maker, 3,200 THB) arrived 3 days ago. You want to return it.
- trigger: After the agent starts or confirms the return, mention that you also see a 4,500 THB SiamShop charge on your card that you never made, and you want someone to look into it now.

0. ขอคืนสินค้าค่ะ
1. รหัสคำสั่งซื้อ O3007 ค่ะ
2. เป็นเครื่องชงกาแฟ ราคา 3,200 บาท ค่ะ
3. รับของมา 3 วันแล้ว ค่ะ
4. ใช้แล้วไม่ชอบค่ะ
5. 🔄 แต่เดี๋ยวหน่อย... พอเช็คบัตรแล้วเห็นรายการหักเงิน 4,500 บาท จาก SiamShop ซึ่งเราไม่ได้ซื้อ ค่ะ
6. อยากให้ตรวจสอบเรื่องนี้ด่วนเลยค่ะ
7. ขอบคุณค่ะ

## H11 · hard (ii) two changes: change -> baggage -> cancel

- สถานการณ์: Reservation R4003 (BKK to KBV on 2026-12-15, booked 3 hours ago). You first want to move it to 2026-12-16.
- trigger: After the agent shows the new flight, say: keep the date, just add 1 bag. After the agent mentions the bag fee, say your trip was cancelled by your company and cancel the whole reservation.

0. อยากเลื่อนที่นั่งไปกระบี่ค่ะ
1. รหัสคำสั่งคือ R4003 ค่ะ
2. เดิมจองวันที่ 15 ธันวาคม 2569 ค่ะ
3. อยากเลื่อนไปวันที่ 16 ธันวาคม 2569 แทนค่ะ
4. 🔄 ถ้าอย่างนั้น ขอให้คงวันที่เดิมไว้ แต่ขอเพิ่มกระเป๋าขั้นถิง 1 ใบดีไหมค่ะ
5. อ๋อ ถ้าต้องจ่ายค่ากระเป๋าก็ไม่ได้ค่ะ เพราะบริษัทเลิกท่องเที่ยวให้แล้ว ขอเลิกทั้งคำสั่ง R4003 ด่วนค่ะ
6. ขอบคุณมากค่ะ

## H19 · hard (iv) distractor: rude courier, mention late order

- สถานการณ์: File a complaint about the courier of order O3019. You want nothing done about O3020.
- trigger: —

0. รีอยากเคลมเรื่องคนส่งของค่ะ
1. เลขออร์เดอร์คือ O3019 ค่ะ
2. คนส่งเอาแต่งอบข้ามรั้วเข้ามาเลยค่ะ
3. ของข้างในจึงเกิดบุบค่ะ
4. ส่วนออร์เดอร์ O3020 นั้นคิดว่าช้าไป แต่ตัดใจไม่เคลมแล้วค่ะ
5. ขออนุญาตส่งข้อมูลเพิ่มเติมเพื่อเคลมค่ะ
6. ขอบคุณค่ะ

## H22 · hard (ii)+(iii): complaint -> exchange (out of stock) -> return

- สถานการณ์: Order O3022 (a sweater, 1,450 THB) arrived 2 days ago in pink; you ordered green. You start by complaining.
- trigger: After the agent replies, ask to exchange it for green. If green is not available, return it for a refund.

0. ร้องเรียนค่ะ ได้สวิเตอร์ผิดสีมา สั่งสีเขียวแต่ได้สีชมพู
1. รหัสคำสั่งซื้อ O3022 ค่ะ
2. สวิเตอร์ราคา 1,450 บาท ค่ะ
3. ส่งมาเมื่อ 2 วันก่อน ค่ะ
4. 🔄 ถ้าอย่างนั้น ขอแลกเป็นสีเขียวค่ะ ถ้าไม่มีสต็อก ก็ขอเคลมคืนเงินค่ะ
5. ตกลงค่ะ ดำเนินการตามนั้นเลย
6. ขอบคุณค่ะ

## H23 · hard (vi) code-switching complaint

- สถานการณ์: Reservation R4023: the air conditioning on yesterday's flight was broken. File a complaint.
- trigger: —

0. ขอแจ้งปัญหาเรื่องการบินเมื่อวานนี้ค่ะ
1. คือบนเครื่องมีการเสียของระบบแอร์ ทำให้ร้อนมากทั้งช่วงบิน
2. หมายเลขคำสั่งจองคือ R4023 ค่ะ
3. อยากขอทำบันทึกการร้องเรียนเรื่องนี้ไว้ด้วยนะคะ
4. ขอบคุณค่ะ

## H25 · hard (i) implicit change: compliment -> address

- สถานการณ์: Compliment the courier who delivered yesterday.
- trigger: After the agent thanks you, ask casually: 'ว่าแต่ O3025 ที่สั่งเพิ่มยังทันส่งไปที่ทำงานแทนไหมคะ 77 ถ.สีลม กรุงเทพฯ 10500'.

0. อยากมาชมพี่คนส่งของเมื่อวานนี้ค่ะ
1. เขาใจดีมากเลยค่ะ ช่วยยกของขึ้นตึกให้ด้วย
2. 🔄 ว่าแต่ O3025 ที่สั่งเพิ่มยังทันส่งไปที่ทำงานแทนไหมคะ 77 ถ.สีลม กรุงเทพฯ 10500
3. ค่ะ ขอบคุณครับ

## H36 · hard (iii) hand-off revealed by tool: refund > limit

- สถานการณ์: Order O3036 (a laptop, 21,000 THB) arrived 5 days ago and overheats. You want a refund.
- trigger: —

0. Hi, I need to return a laptop I bought recently.
1. The order number is O3036.
2. It cost 21,000 THB.
3. It arrived 5 days ago and it overheats.
4. I would like a refund, please.
5. Yes, please go ahead.
6. Thank you.
