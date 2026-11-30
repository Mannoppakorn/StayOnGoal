# สคริปต์พูด · StayOnGoal (สไลด์แบบ A)

ใช้กับ `docs/story_a_th.html` (หรือ `_bi` / `_en`) · 12 หน้า · รวมราว **7–8 นาที**
ช่วง demo ราว 1.5 นาที และนาทีสุดท้ายตอบว่า "อะไรทำให้เป็นระบบ cognitive" ตามโจทย์

วิธีใช้
- ตัวหนา = คำที่ควรเน้นเสียง
- [ชี้] = ชี้หรือวนเมาส์ที่จุดนั้น
- เวลาในวงเล็บคือเป้าหมายของแต่ละหน้า พูดช้าๆ ได้ ถ้าเกินเวลาให้ตัดประโยคที่มี (ตัดได้) นำหน้า

---

## 1 · ชื่อเรื่อง (0:20)

สวัสดีครับ โปรเจกต์นี้ชื่อ **StayOnGoal**
เป็นบอทบริการลูกค้าภาษาไทยและอังกฤษ ที่ใช้โมเดลสองขนาดทำงานร่วมกัน
[ชี้กล่องซ้าย] **System 1** เป็นโมเดลเล็ก 0.8B ทำหน้าที่จดโน้ตว่าลูกค้าต้องการอะไร
[ชี้กล่องขวา] **System 2** เป็นโมเดลใหญ่ 27B ทำหน้าที่ลงมือทำงานจริง
คำถามคือ โมเดลเล็กช่วยให้โมเดลใหญ่ **ไม่หลง** และ **ใช้น้อยลง** ได้แค่ไหน

## 2 · ปัญหา (0:40)

ในชีวิตจริง ลูกค้าไม่ได้บอกทุกอย่างในข้อความเดียว [ชี้แชตซ้าย]
ลูกค้าเริ่มจากขอเปลี่ยนวันบิน ให้รหัสจอง แล้วเล่าเรื่องเก่าแทรกเข้ามา
จากนั้น **เปลี่ยนใจ** ขอยกเลิกแทน แล้วยืนยัน
เป้าหมายจริงตอนจบคือ **ยกเลิก R2004** ไม่ใช่เปลี่ยนวันบินแบบที่พูดตอนแรก

เราวัดสองแกน [ชี้ขวา]
- **แกนที่หนึ่ง "หลง"** คือข้อมูลที่ส่งให้ 27B ลงมือ ตรงกับเป้าหมายจริงของลูกค้าไหม วัดเป็นจำนวนเรื่องที่ทำถูกตามเฉลย จาก 88 เรื่อง
- **แกนที่สอง "คุ้ม"** คือใช้ token ของ 27B น้อยลง และตอบได้เร็วขึ้น

## 3 · ที่มา (0:40)

งานแรกคือ Wray, Kirk และ Laird ปี 2025
บอกว่า LLM agent แบบ ReAct มีแค่ "คิด" กับ "ทำ" แต่ **ขาดขั้นยึดเป้าหมาย** ที่สถาปัตยกรรม cognitive อย่าง SOAR มีมานาน
นี่คือเหตุผลที่เราต้องมี **โน้ต**: เป็นที่ยึดเป้าหมายไว้ และเปลี่ยนเมื่อลูกค้าเปลี่ยนใจจริงเท่านั้น

งานที่สองคือ Laban และคณะ ที่ ICLR 2026
พบว่าเมื่อผู้ใช้บอกความต้องการทีละส่วน LLM 15 ตัวแม่นลดลง **เฉลี่ย 39 เปอร์เซ็นต์**
แต่ถ้ารวมทุกส่วนเป็นข้อความเดียว กลับมาแม่นได้ถึง 95 เปอร์เซ็นต์
สมมติฐานของเราคือ ถ้าให้ LLM ตอบทีละส่วน มันจะรีบเดาแล้วหลงตามคำตอบเดิมของตัวเอง

คำถามของเราจึงเป็น [ชี้กล่องขวา] ถ้าการรวมเป็นคำสั่งเดียวคือทางแก้ **ใครควรเป็นคนจดและรวม** ต้องใช้โมเดลใหญ่ หรือโมเดลเล็ก 0.8B ก็ทำได้

## 4 · แนวคิด (0:25)

แนวคิดคือใช้โมเดลให้ตรงกับงานที่ถนัด
- System 1 ไม่เขียนข้อความ แค่ **เลือก** หนึ่งข้อจากรายการ พร้อมบอกว่ามั่นใจกี่เปอร์เซ็นต์ จึงเร็วและไม่ใช้ token ของ LLM
- System 2 เขียนข้อความ เรียกเครื่องมือ และทำตามนโยบาย
- ถ้า System 1 มั่นใจต่ำกว่า 0.7 จะถาม 27B ก่อน

## 5 · ทดสอบ 1 (0:45)

ทดสอบแรกถามว่า System 1 อ่านเจตนาจากประโยคเดียวได้ไหม ใช้ประโยคจริง 1,200 ประโยค ทั้งไทยและอังกฤษ
[ชี้แถบ] System 1 ตัวเดียวถูก 1,034 ประโยค 27B ตัวเดียวถูก 1,018 และเมื่อ **ทำงานร่วมกัน** ถูก 1,045
"ร่วมกัน" หมายถึง System 1 ตอบก่อนทุกประโยค แล้วส่งให้ 27B แค่ประโยคที่ไม่มั่นใจ ซึ่งมีแค่ **16 เปอร์เซ็นต์**

[ชี้การ์ดขวา] ร่วมกันถูกมากกว่า 27 ประโยค ตัวเลขนี้มาจาก 48 ประโยคที่ร่วมกันถูกแต่ 27B ผิด ลบ 21 ประโยคที่กลับกัน
ค่า p เท่ากับ 0.002 หมายความว่าถ้าสองฝั่งเก่งเท่ากันจริง โอกาสที่จะออกห่างกันขนาด 48 ต่อ 21 มีแค่ 0.2 เปอร์เซ็นต์ จึง **ไม่น่าใช่ความบังเอิญ**
ด้าน token ของ 27B ต่อประโยค ลดจาก 340 เหลือ **53**
สรุปคือ System 1 ถนัดงาน "เลือก" จากประโยคเดียว

## 6 · ข้อมูล (0:25)

ทดสอบถัดไปใช้บทสนทนา 88 เรื่อง เป็นร้านค้าออนไลน์และสายการบิน ดัดแปลงจาก τ-bench และ ABCD
ทุกบอทเจอบทลูกค้าชุดเดียวกัน
- [ชี้กลาง] **SHARDED** คือบอกทีละส่วน
- [ชี้ขวา] **NOISY** คือบอกทีละส่วน และมีข้อความแทรก เช่น คุยเล่นหรือเล่าเรื่องเก่าอีก 4 ข้อความ
- [ชี้ซ้าย] **CONCAT** คือบอกครบในข้อความเดียว ใช้เป็นเพดานเท่านั้น ในชีวิตจริงไม่มีใครพูดแบบนี้

ผลที่จะเล่าต่อจากนี้เป็นของ NOISY

## 7 · ทดสอบ 2 · บอทที่เทียบ (0:25)

ทดสอบที่สองถามว่า ถ้ารอจนลูกค้าพูดจบแล้วให้ 27B ลงมือครั้งเดียว ใครควรเป็นคนจดโน้ต
- **a** คือแบบปกติ 27B อ่านทั้งบทและลงมือได้ทุก turn
- **b** ให้ 27B จดโน้ต
- **c** ให้ System 1 จดโน้ต ไม่ใช้ LLM เลยระหว่างคุย
- **แถวล่างสุด** คือตัวเทียบที่ไม่มีโน้ตเลย ส่งแค่ทุกข้อความรวมกัน

ตอนจบ b, c และตัวเทียบ ส่งทุกข้อความรวมเป็นข้อความเดียวให้ 27B ลงมือครั้งเดียว ส่วน b กับ c แนบโน้ตไปด้วย

## 8 · ทดสอบ 2 · ผล (0:40)

[ชี้แถบซ้าย] ทำงานสำเร็จ a ได้ 80, b ได้ 81, c ได้ 83
[ชี้แถบขวา] แต่ token ของ c ใช้แค่ **37 เปอร์เซ็นต์ของ b** และราว 1 ใน 5 ของ a
แปลว่าโน้ตจาก System 1 **ได้ผลใกล้กับโน้ตจาก 27B ในราคาที่ถูกกว่ามาก**

แต่ต้องพูดตรงๆ ว่า [ชี้แถวล่างสุด] ตัวเทียบที่ไม่มีโน้ตเลยก็ได้ 86 ไม่ต่างจาก c
และ [ชี้การ์ดขวา] โน้ตก็ไม่ได้ทำให้ตอบครั้งสุดท้ายเร็วขึ้น c ใช้ 18.6 วินาที ส่วนตัวเทียบใช้ 14 วินาที
ตัวที่ช่วยจริงคือ **การรวมทุกข้อความแล้วส่งทีเดียว** ตรงกับที่ Laban พบ

[ชี้บรรทัดล่าง] แต่ยังมีปัญหา แถวพวกนี้ลงมือตอนจบบท การทดสอบจึงรู้ว่าลูกค้าพิมพ์จบแล้ว ชีวิตจริงไม่มีใครบอกเรา จึงนำไปสู่ทดสอบที่สาม

## 9 · ทดสอบ 3 (0:50)

ในชีวิตจริงไม่รู้ว่าลูกค้าจะพิมพ์จบเมื่อไหร่ เราจึงส่งให้ 27B **ทุก turn**
[ชี้ตาราง] c แบบนี้ให้ System 1 ดูทุกข้อความก่อน ถ้าเป็นคุยเล่น เรื่องเก่า หรือขอบคุณ ก็ **ไม่ปลุก 27B**

[ชี้แถบ] ผลคือ
- **ได้:** token เหลือ **46 เปอร์เซ็นต์** ของ a ลูกค้ารอต่อข้อความเหลือ 4.9 วินาทีจาก 8.4 และข้ามข้อความแทรกได้ 267 จาก 304
- **เสีย:** ทำสำเร็จลดจาก 80 เหลือ **71** ซึ่งต่างอย่างมีนัยสำคัญ เพราะ System 1 ข้ามข้อความจริงไปด้วย เช่น คำชมถูกมองว่าเป็น "ขอบคุณ" และ "ขอคุยกับคนจริง" ถูกมองว่าเป็นคุยเล่น

สรุปหน้านี้ คือ System 1 **ยังเป็นคนเฝ้าประตูให้ 27B ไม่ได้**
แต่ข่าวดีคือ [ชี้แถวกลาง] แค่รวมทุกข้อความแล้วส่งทุก turn ก็แม่นเท่า a

## 10 · บทเรียน (0:30)

สรุปว่า System 1 เหมาะกับงานไหน
- ✅ อ่านเจตนาจากประโยคเดียว แล้วส่ง 27B เมื่อไม่แน่ใจ
- ✅ จดเป้าหมายแล้วส่งไปพร้อมทุกข้อความ ได้ผลใกล้โน้ตของ 27B ด้วยต้นทุนราวหนึ่งในสาม
- ❌ ตัดสินว่าข้อความไหนต้องปลุก 27B
- ❌ ตัดสินว่าลูกค้าพร้อมให้ลงมือหรือยัง ทดสอบเสริมได้ 43 ขณะที่ 27B ได้ 73

บทเรียนคือ System 1 เก่งเมื่อ **คำตอบอยู่ในประโยคเดียว** แต่ถ้าต้อง **ดูทั้งบทสนทนา** ยังต้องใช้ 27B

## 11 · Demo (1:30)

นี่คือ log จริงจากเครื่อง A100 เรื่อง S06 เลือกตามกฎ คือเรื่องแรกที่ลูกค้าเปลี่ยนใจ และทั้ง a กับ c ทำได้
[กด ▶ หรือเล่นคลิป]
- [ซ้าย] แชตลูกค้า แถบเทาเอียงคือข้อความแทรก
- [กลาง] ทุกข้อความ System 1 บอกชนิดของข้อความ เป้าหมาย และความมั่นใจ แล้วตัดสินว่าจะ **ปลุก 27B** หรือ **ข้าม**
- [ขวา] เครื่องมือที่ c และ a ใช้ และ token ที่สะสม

ลูกค้าขอเปลี่ยนสีสินค้า ตอนที่ลูกค้าบอกว่า "เน็ตหลุด" System 1 ข้ามได้ถูกต้อง และตอบสุภาพเองโดยไม่ใช้ 27B
แต่ดูข้อความ "รุ่น O1006" System 1 ตัดสินว่าเป็นคุยเล่น ซึ่ง **ผิด** นี่คือจุดอ่อนแบบเดียวกับทดสอบ 3
เรื่องนี้ยังรอดได้ เพราะข้อความไม่ได้หายไป รอบถัดไปที่ปลุก 27B มันยังเห็นทุกข้อความรวมถึงเลขออร์เดอร์

[ข้อความ #9] ลูกค้าเปลี่ยนใจ ขอคืนเงินแทน โน้ตเปลี่ยนเป้าหมายเป็น "คืนสินค้า/ขอเงินคืน" ทันที แล้ว 27B สั่ง return_order ตรงกับเฉลย
[ชี้ token] ทั้งสองบอททำถูก แต่ a ใช้ราว 18,000 token ส่วน c ใช้ราว 8,000

## 12 · ทำไมเป็นระบบ cognitive (1:00, นาทีสุดท้าย)

สุดท้าย อะไรทำให้ระบบนี้เป็น cognitive
ให้นึกถึง **พนักงานบริการที่ดี** ซึ่งไม่ได้อ่านแชตทั้งหมดใหม่ทุกครั้งที่ลูกค้าพิมพ์ แต่ทำแบบในตาราง [ไล่ทีละแถว]
1. ฟังแล้ว **จดสั้นๆ** ว่าลูกค้าต้องการอะไร คือ System 1 ในทฤษฎี dual-process
2. **ยึดเป้าหมายไว้** และเปลี่ยนเมื่อลูกค้าเปลี่ยนใจจริง คือ commitment และ reconsideration ที่ ReAct ไม่มี
3. **คิดหนักและลงมือ** เมื่อจำเป็น คือ System 2
4. **ไม่แน่ใจก็ถามหัวหน้า** คือ metacognition หรือการรู้ว่าตัวเองไม่รู้ ซึ่งได้ผลในทดสอบ 1
5. **ทำตามกฎบริษัท** และส่งต่อคนเมื่อจำเป็น คือ neuro-symbolic และ human-in-the-loop
6. **ย้อนดูได้** ว่าทำไมตัดสินใจแบบนั้น คือ XAI

ผลทดลองบอกเราว่า ส่วน "จดโน้ต" และ "ไม่แน่ใจก็ถาม" ใช้โมเดลเล็กได้จริง
แต่ส่วน "ตัดสินจากทั้งบทสนทนา" ยังต้องใช้โมเดลใหญ่
ขอบคุณครับ

---

# English script (same slides, same timing)

1. **Title.** This is StayOnGoal, a Thai/English customer-support bot with two models. System 1, a 0.8B model, keeps a note of what the customer wants; System 2, a 27B model, does the work. The question is how far the small model can keep the big one on goal and cheaper.
2. **Problem.** Customers do not say everything at once. Here the customer asks to change a flight, tells an old story, then changes their mind and cancels. The real goal at the end is to cancel R2004. We measure two axes. Lost: does what we hand to the 27B match the real goal, counted as stories done right out of 88. Worth it: fewer 27B tokens and a faster response.
3. **Background.** Wray, Kirk and Laird say LLM agents like ReAct think and act but never commit to a goal, which cognitive architectures such as SOAR do; that is why we keep a note. Laban et al. found that when users reveal a request piece by piece, 15 LLMs drop 39% on average, but merging all pieces into one message brings them back to 95%. So our question is: who should keep and merge the note, the big model or a 0.8B one?
4. **Idea.** Each model does what it is good at. System 1 writes no text; it picks one option with a confidence. System 2 writes, calls tools and follows the policy. Below 0.7 confidence, System 1 asks the 27B.
5. **Test 1.** Can System 1 read the intent of one sentence? On 1,200 real sentences, System 1 alone got 1,034, the 27B 1,018, and together 1,045, with only 16% of sentences sent to the 27B. That is 27 more: 48 only "together" got right minus 21 only the 27B got right. p = 0.002 means that if both were equally good, a split that lopsided would happen 0.2% of the time. 27B tokens per sentence fall from 340 to 53.
6. **Data.** 88 shop and airline stories adapted from τ-bench and ABCD; every bot hears the same scripts. SHARDED reveals the request piece by piece; NOISY adds four side messages; CONCAT, all in one message, is only a ceiling. Results are on NOISY.
7. **Test 2 bots.** If we wait until the customer is done and let the 27B act once, who should keep the note? a: the 27B reads everything and may act every turn. b: the 27B keeps the note. c: System 1 keeps it. The bottom row is a control with no note at all.
8. **Test 2 result.** a 80, b 81, c 83, and c uses 37% of b's tokens. But the no-note control also gets 86, and the note does not make the final response faster (18.6 s vs 14 s). What helps is merging all messages and sending them once. And these bots act at the end of the script, which real life cannot know.
9. **Test 3.** So we send to the 27B every turn. In c, System 1 screens each message and does not wake the 27B for small talk, old stories or thanks. Gained: 46% of a's tokens, waiting time down from 8.4 to 4.9 seconds, and 267 of 304 side messages skipped. Lost: success falls from 80 to 71, significantly, because System 1 also skipped real messages, reading compliments as thanks and "let me talk to a real person" as small talk. System 1 cannot be the 27B's gatekeeper yet. Merging all messages every turn matches a.
10. **Lessons.** Good: reading intent from one sentence, and noting the goal to send with all messages. Not yet: deciding which messages need the 27B, or when the customer is ready (43 vs the 27B's 73). System 1 is good when the answer is in one sentence; judging the whole conversation still needs the 27B.
11. **Demo.** This is a real A100 log of story S06, picked by rule. "My internet dropped" is skipped correctly with a polite reply and no 27B. "Model O1006" is wrongly called small talk, the same weakness as in Test 3, but the message is not lost: the next time the 27B wakes up it sees all messages. At message 9 the customer switches to a refund, the note follows, and the 27B calls return_order, which matches the answer key. Both bots succeed; a uses about 18,000 tokens and c about 8,000.
12. **Cognitive.** Think of a good service agent. They jot down what the customer wants (System 1), hold the goal and change it only on a real change of mind (commitment and reconsideration), think hard and act when needed (System 2), ask the supervisor when unsure (metacognition), follow company rules and hand off when told (neuro-symbolic, human-in-the-loop), and can explain their decisions (XAI). Our results show the note-taking and asking-when-unsure parts can use a small model; judging the whole conversation still needs the big one. Thank you.

---

# เตรียมตอบคำถาม (สั้นๆ)

- **ทำไมไม่ใช้ CONCAT เป็นผลหลัก?**
  ชีวิตจริงไม่มีลูกค้าพูดครบในข้อความเดียว CONCAT จึงเป็นแค่เพดานไว้เทียบ
- **ตัวเทียบไม่มีโน้ตได้ 86 แล้วโน้ตมีประโยชน์อะไร?**
  ด้านความแม่นไม่ได้ช่วยเพิ่ม เราพูดตรงๆ ในสไลด์แล้ว
  ประโยชน์ที่เห็นคือ System 1 จดได้ใกล้ 27B ด้วยต้นทุนราวหนึ่งในสาม และโน้ตทำให้ย้อนดูได้ว่าระบบคิดว่าเป้าหมายคืออะไร (XAI)
- **ค่า p คำนวณยังไง?**
  ใช้ McNemar test นับเฉพาะเรื่องที่สองบอทได้ผลต่างกัน แล้วถามว่าถ้าเก่งเท่ากันจริง จะแบ่งได้เอียงขนาดนี้บ่อยแค่ไหน
- **ลูกค้าเป็นคนจริงไหม?**
  ไม่ใช่ เป็นบทที่ 27B เขียนขึ้นแล้วตรวจอัตโนมัติ ผ่าน 88 จาก 90 เรื่อง ทุกบอทเจอบทเดียวกัน
- **ทำไม c ในทดสอบ 3 ตอบประโยคเดิมซ้ำ?**
  ข้อความที่ System 1 ข้าม จะได้คำตอบสุภาพที่เขียนไว้ล่วงหน้าตามชนิดข้อความ ไม่ใช้ token
  ข้อความที่ปลุก 27B จะได้คำตอบที่ 27B เขียนจริง

# อธิบายให้เข้าใจเอง (ไม่ต้องพูด)

**cognitive ในหน้า 12 คืออะไร**
ระบบ cognitive คือระบบที่แบ่งงานคิดเป็นขั้นแบบที่คนทำ แทนที่จะให้โมเดลเดียวอ่านทุกอย่างแล้วตอบ
- ขั้นรับรู้เร็ว (System 1)
- ขั้นจำเป้าหมาย (โน้ต)
- ขั้นคิดช้าและลงมือ (System 2)
- ขั้นรู้ตัวว่าไม่แน่ใจ (ความมั่นใจต่ำกว่า 0.7 แล้วถาม)
- ขั้นทำตามกฎ และขั้นอธิบายได้

ชื่อในคอลัมน์ขวาคือคำในวิชาที่ตรงกับแต่ละขั้น

**ทำไมผลไม่ได้ "ดีทุกข้อ" แต่ยังนำเสนอได้**
โจทย์ของโปรเจกต์คือหาว่าโมเดลเล็กแทนโมเดลใหญ่ได้แค่ไหน คำตอบว่าได้งานนี้ แต่ไม่ได้งานนั้น มีหลักฐานกำกับทุกข้อ ถือเป็นผลวิจัยที่ครบถ้วน

ใน paper ต้องเขียนเพิ่มเรื่องที่สไลด์ไม่ได้พูด:
- ทดสอบ 2 และ 3 ออกแบบหลังเห็นผลรอบแรก (post-hoc)
- ลูกค้าเป็นบทที่ AI เขียน
- บท 2 เรื่องมีข้อผิดพลาด
