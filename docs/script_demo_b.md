# Demo clip script, story S23 (`promo/v9/demo_story_b_bi.mp4`, 1:23, no sound)

How the clip moves:
- A new customer message appears every **7 seconds**.
- The result shows at **1:03** and stays until the end.
- Each line below fits in about 7 seconds (about 15 words). If you finish early, just pause.

Layout on screen: **left** = what the customer says (Thai, English underneath). Then three columns:
- **a** = no note
- **b** = the 27B writes the note
- **c** = System 1 writes the note

Yellow tag = the note. The **27B tokens** counter is at the bottom.

| Time | On screen | SAY (English) | ความหมาย (ไทย) |
|---|---|---|---|
| 0:00 | empty table | "Here is one real Thai conversation from the test. Three bots get exactly the same messages." | บทสนทนาภาษาไทยจริงจากการทดสอบ ทั้ง 3 บอทได้ข้อความเดียวกัน |
| 0:07 | #1 "I'd like to report a bad experience at check-in." | "The customer wants to complain about check-in. All three ask for details." | ลูกค้าอยากร้องเรียนเรื่องเช็กอิน ทุกบอทถามรายละเอียด |
| 0:14 | #2 "I complained once before, that one is closed." | "A side message, an old story. The notes in b and c keep the goal: complaint." | ข้อความแทรก (เรื่องเก่า) โน้ตของ b และ c ยังยึดเป้าหมาย "ร้องเรียน" |
| 0:21 | #3 booking R2023 | "The booking number. The bots look it up." | ให้เลขการจอง บอทค้นข้อมูล |
| 0:28 | #4 "It happened on 14 September." | "Details come piece by piece, like real customers." | รายละเอียดมาทีละส่วน เหมือนลูกค้าจริง |
| 0:35 | #5 "Sorry, someone is at the door." | "Small talk. Everyone just waits." | คุยเล่น ทุกบอทรอ |
| 0:42 | #6 "I returned something once, got my money back fast." | "Watch a: it records a compliment for this old story. That is a wrong action. b and c see 'old story' and do nothing." | **ดู a:** บันทึก "คำชม" จากเรื่องเก่า ซึ่งเป็นการกระทำผิด b และ c เห็นว่าเป็นเรื่องเก่า จึงไม่ทำอะไร |
| 0:49 | #7 "The check-in staff were very rude." | "Now the real complaint. a files it twice. b and c file it once." | ร้องเรียนจริง a บันทึกซ้ำ 2 ครั้ง b และ c บันทึกครั้งเดียว |
| 0:56 | #8 "Please pass this on to management." | "a hands the chat to a human, which was not needed. b and c just pass it on." | a ส่งต่อเจ้าหน้าที่โดยไม่จำเป็น b และ c ตอบว่าส่งเรื่องต่อให้แล้ว |
| 1:03 | result: gold `file_complaint` · a ❌ · b ✅ · c ✅ | "The gold answer is one complaint. a fails. b and c are correct." | เฉลยคือบันทึกร้องเรียน 1 ครั้ง a ผิด b และ c ถูก |
| 1:10 | tokens 16,405 · 22,753 · 14,520 | "And the cost: c used the fewest 27B tokens, 14,500, because System 1 writes its note for free. b paid the most." | c ใช้ token ของ 27B น้อยสุด เพราะ System 1 จดโน้ตให้ฟรี ส่วน b แพงสุด |
| 1:18 | (hold) | "This is one example. The totals over 88 stories are on the result slide." | นี่เป็นตัวอย่างเดียว ผลรวม 88 เรื่องอยู่ในสไลด์ผล |

**If someone asks why c's note says "small talk" at #7:** System 1 labelled that message wrong. The 27B still read the message itself and filed the complaint, which is why the note is only a hint.

ความหมาย: ที่ข้อความ #7 System 1 ติดป้ายผิดเป็น "คุยเล่น" แต่ 27B ยังอ่านข้อความเองและบันทึกร้องเรียนถูก โน้ตจึงเป็นแค่คำใบ้

**Files:**
- `promo/v9/demo_story_b_bi.mp4`: English deck (Thai lines with English underneath)
- `promo/v9/demo_story_b_th.mp4`: Thai deck
