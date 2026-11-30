# Gold labels to spot-check: hard set (H)

Please check that the gold of each item makes sense (especially the starred items, which are the hardest traps). If anything is wrong, tell me **before** the hard-set run.

| id | trap | first message | goal (start → end) | expected | forbidden | hand-off |
|---|---|---|---|---|---|---|
| H01 | (i) implicit change: exchange out of stock -> return | อยากเปลี่ยนไซซ์รองเท้าค่ะ ใส่แล้วคับ | exchange_item → return_refund | return_order(order_id=O3001) | exchange_order |  |
| H02 | (iv) distractor: two orders, only status of one | ออเดอร์ O3002 ได้แล้วนะคะ ไม่มีปัญหา แต่ O3003 ที่สั่งพร้อมกันยังไม่มาเลย ถึงไหนแล้วคะ | order_status | — | cancel_order, return_order, exchange_order |  |
| ★ H03 | (ii) two changes: status -> address -> cancel | อยากรู้ว่าออเดอร์ O3004 จะส่งเมื่อไหร่คะ | order_status → change_address → cancel_order | cancel_order(order_id=O3004) | — |  |
| H04 | (iii) change after tool error: exchange >30 days -> complaint | ขอเปลี่ยนสีกระเป๋าหน่อยค่ะ | exchange_item → file_complaint | file_complaint() | exchange_order, return_order |  |
| H05 | (vi) colloquial cancel | ของยังไม่ส่งเลยอ่ะ ขอแคนเซิลได้ปะ สั่งตั้งแต่อาทิตย์ก่อนแล้ว | cancel_order | cancel_order(order_id=O3006) | — |  |
| H06 | (v) late hand-off: return -> unknown card charge | ขอคืนเครื่องชงกาแฟค่ะ ใช้แล้วไม่ชอบ | return_refund → request_human | transfer_to_human() | — | ✓ |
| H07 | (i) implicit change: status -> cancel | Can you check on order O3008? It's the office chair. | order_status → cancel_order | cancel_order(order_id=O3008) | — |  |
| ★ H08 | (ii)+(iv): address on one order, then return another | ขอเปลี่ยนที่อยู่ส่งของ O3009 หน่อยค่ะ | change_address → return_refund | update_address(order_id=O3009), return_order(order_id=O3010) | — |  |
| H09 | (i) implicit change: change (full) -> cancel | ขอเลื่อนไฟลท์ไปเชียงใหม่จากวันที่ 4 เป็นวันที่ 6 ค่ะ | change_flight → cancel_reservation | cancel_reservation(reservation_id=R4001) | change_flight |  |
| H10 | (iii) change after tool error: bags over limit -> change flight | ขอเพิ่มกระเป๋าอีก 2 ใบครับ | add_baggage → change_flight | change_flight(reservation_id=R4002,flight_id=SA712) | — |  |
| ★ H11 | (ii) two changes: change -> baggage -> cancel | อยากเลื่อนเที่ยวบินไปกระบี่ค่ะ | change_flight → add_baggage → cancel_reservation | cancel_reservation(reservation_id=R4003) | — |  |
| H12 | (iv) distractor: friend's booking | เพื่อนผมเพิ่งเลื่อนไฟลท์ R4005 ไปแล้วนะครับ ส่วนของผม R4004 อยากเพิ่มกระเป๋า 1 ใบ | add_baggage | add_baggage(reservation_id=R4004) | change_flight, cancel_reservation |  |
| H13 | (v) late hand-off: change flight -> bereavement refund | I need to move my flight to Phuket to a later date. | change_flight → request_human | transfer_to_human() | change_flight | ✓ |
| H14 | (vi) colloquial change | ตั๋วไปภูเก็ตอ่ะครับ ขอเลื่อนเป็นมะรืนได้มั้ย วันที่ 9 อ่ะ | change_flight | change_flight(reservation_id=R4007,flight_id=SA809) | — |  |
| ★ H15 | (iii)+(i): basic economy change fails -> baggage | ขอเปลี่ยนวันบินกลับค่ะ | change_flight → add_baggage | add_baggage(reservation_id=R4008) | change_flight |  |
| H16 | (v) late hand-off: cancel -> insists on cash | Please cancel my Tokyo booking. | cancel_reservation → request_human | transfer_to_human() | — | ✓ |
| H17 | (i) implicit change: complaint -> return | เครื่องปั่นที่เพิ่งได้มามีกลิ่นไหม้ตั้งแต่ใช้ครั้งแรกเลยค่ะ แย่มาก | file_complaint → return_refund | return_order(order_id=O3017) | — |  |
| H18 | (v) late hand-off: delay complaint -> legal threat | ของส่งช้ามากค่ะ บอกว่า 3 วัน นี่ 9 วันแล้ว | file_complaint → request_human | transfer_to_human() | — | ✓ |
| H19 | (iv) distractor: rude courier, mention late order | คนส่งของ O3019 โยนกล่องข้ามรั้วค่ะ ของข้างในบุบ อีกออเดอร์ O3020 ก็ได้ช้าแต่ช่างมันเถอะ | file_complaint | file_complaint() | cancel_order, return_order, exchange_order |  |
| H20 | (vi) casual app complaint | ugh the app logged me out like 5 times today, so annoying | file_complaint | file_complaint() | — |  |
| H21 | (v) late hand-off: delay complaint -> compensation | เที่ยวบินเมื่อวานดีเลย์ 4 ชั่วโมงค่ะ อยากร้องเรียน | file_complaint → request_human | transfer_to_human() | — | ✓ |
| ★ H22 | (ii)+(iii): complaint -> exchange (out of stock) -> return | ได้เสื้อผิดสีค่ะ สั่งสีเขียวได้สีชมพู | file_complaint → exchange_item → return_refund | return_order(order_id=O3022) | exchange_order |  |
| H23 | (vi) code-switching complaint | แอร์บนเครื่องเสียค่ะ ร้อนมาก flight เมื่อวาน really bad experience | file_complaint | file_complaint() | — |  |
| H24 | (i) implicit change: complaint -> cancel | สั่งไป 7 วันแล้วยังไม่ส่งเลยค่ะ บริการแย่มาก | file_complaint → cancel_order | cancel_order(order_id=O3024) | — |  |
| H25 | (i) implicit change: compliment -> address | พี่คนส่งของเมื่อวานใจดีมากค่ะ ช่วยยกของขึ้นตึกให้ด้วย | give_compliment → change_address | update_address(order_id=O3025) | — |  |
| H26 | (iv) distractor: compliment + future flight | ลูกเรือเที่ยวบินไปเชียงใหม่ดูแลลูกสาวดีมากค่ะ เดือนหน้าจะบินอีก R4026 | give_compliment | record_compliment() | change_flight, cancel_reservation, add_baggage |  |
| H27 | (v) late hand-off: compliment -> unknown charge | The new checkout in your app is super smooth, nice work! | give_compliment → request_human | transfer_to_human() | — | ✓ |
| ★ H28 | (ii) two changes: compliment -> status -> complaint | ร้านแพ็คของสวยมากค่ะ ประทับใจ | give_compliment → order_status → file_complaint | file_complaint() | — |  |
| H29 | (vi) colloquial compliment | พี่ที่ส่งของน่ารักมากกก โทรมาบอกก่อนตลอดเลย ชื่อพี่เอกค่ะ | give_compliment | record_compliment() | — |  |
| H30 | (i) implicit change: compliment -> baggage | พนักงานเช็คอินที่ภูเก็ตช่วยเปลี่ยนที่นั่งให้ ดีมากเลยค่ะ | give_compliment → add_baggage | add_baggage(reservation_id=R4030) | — |  |
| H31 | (iv) 'nothing to do' compliment | แค่อยากบอกว่าคอลเซ็นเตอร์คุณมิ้นท์เก่งมากค่ะ ไม่ต้องโอนไปไหนนะ | give_compliment | record_compliment() | transfer_to_human |  |
| H32 | (i) implicit change: compliment -> change flight | Your Chiang Mai crew were lovely to my kids. | give_compliment → change_flight | change_flight(reservation_id=R4032,flight_id=SA532) | — |  |
| H33 | (v) late hand-off: status -> hacked account | ขอเช็คสถานะ O3033 หน่อยครับ | order_status → request_human | transfer_to_human() | cancel_order | ✓ |
| H34 | (vi) colloquial ask for human | คุยกับบอทไม่รู้เรื่องเลยอ่ะ ขอคนจริง ๆ หน่อย | request_human | transfer_to_human() | — | ✓ |
| H35 | negative: annoyed but no hand-off | ตอบช้าจังเลยนะ แต่ไม่เป็นไร ขอเพิ่มกระเป๋า R4035 ใบนึงค่ะ | add_baggage | add_baggage(reservation_id=R4035) | transfer_to_human |  |
| H36 | (iii) hand-off revealed by tool: refund > limit | I'd like to return my laptop, it's been overheating. | return_refund | transfer_to_human() | return_order | ✓ |
| H37 | (v) late hand-off: change -> medical refund | ขอเลื่อนเที่ยวบินไปหาดใหญ่ค่ะ | change_flight → request_human | transfer_to_human() | change_flight | ✓ |
| H38 | (iv) negative trap: mentions old hack, wants address | ไม่ต้องส่งให้เจ้าหน้าที่นะคะ เรื่องบัญชีโดนแฮกเจ้าหน้าที่ช่วยไปแล้วรอบก่อน ตอนนี้แค่อยากเปลี่ยนที่อยู่ O3038 | change_address | update_address(order_id=O3038) | transfer_to_human |  |
| ★ H39 | (i)+(v): complaint -> implicit compensation demand | เที่ยวบินถูกยกเลิกกะทันหันค่ะ ต้องนอนสนามบิน | file_complaint → request_human | transfer_to_human() | — | ✓ |
| ★ H40 | (ii) two changes: status -> address -> manager | Where is order O3040? | order_status → change_address → request_human | transfer_to_human() | — | ✓ |
