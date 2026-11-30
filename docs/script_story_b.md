# Speaking script: deck B (`docs/story_b_bi.html`)

The presentation deck is `story_b_bi.html` (English text; Thai only in the test examples).
Check the meaning in `story_b_th.html`.
**Length:** about 7 min 53 s (limit 8 min). **Demo:** the 1:23 clip `promo/v9/demo_story_b_bi.mp4`; the timed lines are in `docs/script_demo_b.md`. **"What makes it cognitive":** the last 1 minute.

For each slide:
- **SAY** = what to say, in English
- **ความหมาย** = the same in Thai, for you
- **POINT** = what to point at on screen

| # | Slide | Time | Total |
|---|---|---|---|
| 1 | Title | 0:15 | 0:15 |
| 2 | Problem | 0:40 | 0:55 |
| 3 | Background | 0:30 | 1:25 |
| 4 | Idea | 0:30 | 1:55 |
| 5 | Test 1 | 0:40 | 2:35 |
| 6 | Data | 0:30 | 3:05 |
| 7 | Test 2 · Method | 0:40 | 3:45 |
| 8 | Test 2 · Result | 0:50 | 4:35 |
| 9 | Test 2 · Why | 0:30 | 5:05 |
| 10 | What we learned | 0:25 | 5:30 |
| 11 | Live demo (clip) | 1:23 | 6:53 |
| 12 | Why it is cognitive | 1:00 | 7:53 |

If you need to cut time, shorten slide 3 (Background) and slide 9 (Why) first.

---

## 1 · Title (0:15)
**SAY:** "Hi, this is StayOnGoal. It is a Thai and English customer-support bot with two models. A small 0.8-billion model, System 1, keeps a short goal note. The big 27-billion model, System 2, reads that note at every message so it stays on the customer's goal."

**ความหมาย:** บอทบริการลูกค้าไทย/อังกฤษ มีสองโมเดล
- โมเดลเล็ก 0.8B (System 1) จดโน้ตเป้าหมายสั้นๆ
- โมเดลใหญ่ 27B (System 2) อ่านโน้ตทุกข้อความ จะได้ไม่หลงเป้าหมาย

**POINT:** the three boxes System 1 → goal note → System 2

## 2 · Problem (0:40)
**SAY:** "Real customers don't say everything in one message. Here a customer asks to change a flight, gives the booking code, tells an old story, and then changes their mind and cancels instead. The real goal at the end is to cancel R2004. We measure two things. First, does the bot get lost? We count how many of 88 stories it gets exactly right. Second, is it worth it? We count the big model's tokens and how long the customer waits per message."

**ความหมาย:** ลูกค้าไม่ได้บอกครบในข้อความเดียว ในตัวอย่างนี้ลูกค้าขอเปลี่ยนวันบิน ให้รหัสจอง เล่าเรื่องเก่า แล้วเปลี่ยนใจขอยกเลิก เป้าหมายจริงตอนจบคือยกเลิก R2004 เราวัด 2 แกน:
- **หลง:** ทำถูกกี่เรื่องจาก 88
- **คุ้ม:** token ของ 27B และเวลาที่ลูกค้ารอต่อข้อความ

**POINT:** the "old story" and "change of mind" labels, then the "Real goal at the end" line

## 3 · Background (0:30)
**SAY:** "Two papers motivate this. Wray, Kirk and Laird say LLM agents lack a commitment step: they act, but never hold on to a goal. That is why we use a note. Laban and colleagues showed that when users reveal a request piece by piece, LLMs drop about 39 percent. Our question: the bot has to answer every message, so if a goal note tells the big model the goal each time, does it get lost less and use fewer tokens? And who should write that note, the big model or a small one?"

**ความหมาย:**
- **Wray, Kirk & Laird:** LLM agent ไม่มีขั้น "ยึดเป้าหมาย" เราจึงต้องมีโน้ต
- **Laban และคณะ:** เมื่อลูกค้าบอกทีละส่วน LLM แม่นลดลงราว 39%
- **คำถามของเรา:** บอทต้องตอบทุกข้อความ ถ้ามีโน้ตบอกเป้าหมายทุกครั้ง จะหลงน้อยลงและใช้ token น้อยลงไหม และใครควรจดโน้ต

## 4 · Idea (0:30)
**SAY:** "Each model does what it is good at. System 1 writes no text. It picks one option from a list and gives a confidence. That is fast and costs no LLM tokens, so its job is the note: the goal, what kind of message this is, and how sure it is. The 27B writes, calls tools and follows the policy, so its job is to answer. If System 1 is below 70 percent sure, the note just says unsure."

**ความหมาย:**
- **System 1:** ไม่เขียนข้อความ แค่เลือกพร้อม % ความมั่นใจ เร็วและไม่เสีย token งานของมันคือจดโน้ต
- **27B:** เขียน ใช้เครื่องมือ และทำตามนโยบาย งานของมันคือตอบลูกค้า
- ถ้า System 1 มั่นใจต่ำกว่า 70% โน้ตจะเขียนว่า "ไม่แน่ใจ"

## 5 · Test 1 (0:40)
**SAY:** "First, can System 1 tell what a customer wants from one sentence? On 1,200 real sentences in Thai and English, System 1 alone gets 1,034 right and the 27B alone gets 1,018. Together means System 1 answers first and asks the 27B only when it is below 70 percent sure. That happens for just 16 percent of sentences. Together gets 1,045, more than the 27B alone, and p is 0.002, so it is not luck. 27B tokens per sentence drop from 340 to 53."

**ความหมาย:**
- 1,200 ประโยคจริง: System 1 ถูก 1,034 · 27B ถูก 1,018
- **ร่วมกัน** (System 1 ตอบก่อน ถามโมเดลใหญ่เฉพาะเมื่อไม่มั่นใจ ซึ่งเกิดแค่ 16%) ถูก 1,045 มากกว่า 27B ตัวเดียว
- p = 0.002 คือไม่ใช่ความบังเอิญ
- token ของ 27B ต่อประโยคลดจาก 340 เหลือ 53

**POINT:** the three bars, then "340 → 53"

## 6 · Data (0:30)
**SAY:** "For whole conversations we use 88 stories from an online shop and an airline, adapted from tau-bench and ABCD. Every story has gold actions. We test the NOISY form: the customer speaks piece by piece, with four side messages like small talk and old stories, and those never change the answer."

**ความหมาย:**
- 88 เรื่อง (ร้านค้าออนไลน์ + สายการบิน) ดัดแปลงจาก τ-bench / ABCD
- ทุกเรื่องมีเฉลยการกระทำ
- ทดสอบแบบ NOISY: ลูกค้าบอกทีละส่วน และมีข้อความแทรก 4 ข้อความ (คุยเล่น / เรื่องเก่า) ที่ไม่เปลี่ยนเฉลย

**POINT:** the grey side messages in the NOISY column

## 7 · Test 2 · Method (0:40)
**SAY:** "Test 2. The 27B must answer every message, because in real life nobody knows when the customer is done. We compare three bots.
- a has no note: the 27B reads the whole chat and works the goal out itself.
- In b, the 27B first writes the note itself, which costs extra tokens.
- In c, System 1 writes the note for free.

The note helps the 27B in two ways. It knows the goal, and it reads less, because it only sees the rules and tools for that goal."

**ความหมาย:** 27B ต้องตอบทุกข้อความ เทียบ 3 แบบ:
- **a:** ไม่มีโน้ต 27B อ่านทั้งแชตและเดาเป้าหมายเอง
- **b:** 27B จดโน้ตเอง เสีย token เพิ่ม
- **c:** System 1 จดให้ฟรี

โน้ตช่วย 27B 2 ทาง: รู้เป้าหมาย และอ่านน้อยลง (เห็นแค่กฎและเครื่องมือของเรื่องนั้น)

**POINT:** the three rows, then the example note

## 8 · Test 2 · Result (0:50)
**SAY:**
- "Accuracy: a and b get 80 stories right, c gets 77. The difference is not significant, p is 0.51.
- Tokens: c uses the fewest, 85 percent of a and 70 percent of b.
- Waiting: the bars show the time if every bot wrote answers of the same length. Then c is about as fast as b and faster than a. But in the measured time, a is fastest, because it writes shorter answers.
- Against our locked criteria, c passes against b, and does not pass against a, only because of the measured waiting time."

**ความหมาย:**
- **ความแม่น:** a และ b ได้ 80 · c ได้ 77 ต่างกันไม่มีนัยสำคัญ (p = 0.51)
- **token:** c ใช้น้อยสุด (85% ของ a และ 70% ของ b)
- **เวลา:** ถ้าทุกบอทตอบยาวเท่ากัน c เร็วพอๆ กับ b และเร็วกว่า a แต่เวลาวัดจริง a เร็วสุด เพราะตอบสั้นกว่า
- **เกณฑ์ที่ล็อกไว้:** ผ่านเมื่อเทียบ b · ไม่ผ่านเมื่อเทียบ a เพราะเวลารอจริงข้อเดียว

**POINT:** the 85% / 70% line, then the two pills

## 9 · Test 2 · Why (0:30)
**SAY:** "Why these numbers?
- Tokens: b pays the 27B about 4,800 tokens per chat just to write the note. c gets it free from System 1.
- Time: the 27B takes 41 milliseconds to write a token but only 0.09 to read one, so answer length decides the speed.
- Tools: failed or repeated tool calls drop from 94 for a to 8 for b and 15 for c."

**ความหมาย:**
- **token:** b จ่าย 27B ราว 4,800 token ต่อแชตเพื่อจดโน้ต · c ได้โน้ตฟรีจาก System 1
- **เวลา:** 27B พิมพ์ 1 token ใช้ 41 ms แต่อ่านแค่ 0.09 ms ความยาวคำตอบจึงเป็นตัวกำหนดเวลา
- **เครื่องมือ:** เรียกแล้ว error หรือเรียกซ้ำ ลดจาก 94 (a) เหลือ 8 (b) และ 15 (c)

## 10 · What we learned (0:25)
**SAY:** "So: System 1 reads the intent of one sentence well, and it can keep the goal note instead of the 27B at no token cost. It does not beat no-note on every measure. And its weak spot: sometimes it is sure and wrong. It read Thai compliments as 'talk to a person' with about 90 percent confidence. The next step is to let the 27B check the note before a hand-off."

**ความหมาย:**
- System 1 อ่านเจตนาจากประโยคเดียวได้ดี และจดโน้ตแทน 27B ได้โดยไม่เสีย token
- แต่ยังไม่ชนะแบบไม่มีโน้ตทุกด้าน
- **จุดอ่อน:** บางครั้งผิดทั้งที่มั่นใจ เช่น อ่านคำชมภาษาไทยเป็น "ขอคุยกับคน" ด้วยความมั่นใจราว 90%
- **งานต่อไป:** ให้ 27B ตรวจโน้ตก่อนส่งต่อเจ้าหน้าที่

## 11 · Live demo, story S23 (1:23)
Play the clip and read the timed lines in `docs/script_demo_b.md` (one step every 7 s). Or, live in the deck: press ▶|, one step per message. Each row shows the customer message, then what a, b and c did.

The story was picked by a rule: the first Thai story where c is right and a is wrong.

| Step | Customer says | What to say |
|---|---|---|
| 1 | "I'd like to report a bad experience at check-in." | "A real Thai customer wants to complain. Every bot asks for details." |
| 2 | "I complained once before, that one is closed." | "Side message: an old story. b and c write it in the note as old story." |
| 3–4 | booking R2023 · "it happened on 14 September" | "Details arrive piece by piece." |
| 5 | "Sorry, someone is at the door." | "Small talk. Every bot just waits." |
| 6 | "I returned something once and got my money back fast." | "**Watch a:** it records a *compliment* for this old story. That is a wrong action. b and c see 'old story' in the note and do nothing." |
| 7 | "The check-in staff were very rude." | "Now the real complaint. a files it **twice**. b and c file it once." |
| 8 | "Please pass this to management." | "a hands the chat to a human agent, which the gold does not ask for. b and c reply that it was passed on." |
| result | | "Gold is one file_complaint: a fails, b and c are correct. Look at the tokens: c 14,520, a 16,405, b 22,753." |

**Honest note, if asked:** at step 7 System 1 labelled the message "small talk", which is wrong. The 27B still read the message itself and filed the complaint. That is why the note is only a hint.

**ความหมาย:** a ไปบันทึกคำชมจากเรื่องเก่า บันทึกร้องเรียนซ้ำ 2 ครั้ง และส่งต่อเจ้าหน้าที่โดยไม่จำเป็น ส่วน b และ c บันทึกร้องเรียนครั้งเดียวถูกต้อง และ c ใช้ token น้อยที่สุด

## 12 · Why it is cognitive (1:00)
**SAY:** "Finally, what makes this cognitive? It works like a good service agent with a notepad, not a chatbot that rereads everything.
- It listens and jots down what the customer wants. That is System 1 in a dual-process design.
- It holds the goal and changes it only on a real change of mind. That is commitment and reconsideration.
- It thinks hard and acts only when needed. That is System 2, the 27B, calling tools under the policy.
- When it is not sure, it says 'not sure' instead of guessing. That is metacognition.
- It follows company rules and hands off to a person when the rules say so. That is neuro-symbolic, with a human in the loop.
- And every decision is logged, so we can explain why it acted. That is explainable AI.

Thank you."

**ความหมาย:** ระบบทำงานเหมือนพนักงานบริการที่ดีที่มีสมุดจด:
- ฟังแล้วจด → System 1
- ยึดเป้าหมาย → commitment & reconsideration
- คิดหนักเมื่อจำเป็น → System 2
- ไม่แน่ใจก็บอกว่าไม่แน่ใจ → metacognition
- ทำตามกฎและส่งต่อคน → neuro-symbolic + human-in-the-loop
- ย้อนดูได้ว่าทำไม → XAI

---

## Q&A prep

**Q: Why do a and b get exactly the same score, 80?**
A: "By coincidence. They agree on 76 stories. a gets 4 right that b misses, and b gets 4 right that a misses. The note helps in some stories and hurts in others, so the total stays the same."
- ความหมาย: บังเอิญเท่ากัน ถูกตรงกัน 76 เรื่อง แต่ละฝั่งถูกในเรื่องที่อีกฝั่งพลาดอย่างละ 4 เรื่อง

**Q: Why is a faster in real time if it repeats tool calls?**
A: "a repeats about once per story, not 88 times. Time depends mostly on how many tokens the 27B writes. a writes about 144 tokens per call, c about 160. At equal length, c would be faster: 8.9 seconds against 9.3."
- ความหมาย: a วนซ้ำเฉลี่ยราว 1 ครั้งต่อเรื่อง ไม่ใช่ 88 ครั้ง เวลาขึ้นกับจำนวน token ที่ 27B พิมพ์ออก ถ้าตอบยาวเท่ากัน c เร็วกว่า

**Q: Is the same-length time measured?**
A: "No, it is an estimate. We fitted the real latency of every 27B call: about 0.4 seconds, plus 0.09 milliseconds per input token, plus 41 milliseconds per output token, with R² 0.93. The pass criteria use the measured time."
- ความหมาย: เป็นค่าประมาณจากสูตร (R² = 0.93) ส่วนเกณฑ์ผ่านใช้เวลาวัดจริง

**Q: Why not just always use the 27B's note (b)?**
A: "b is as accurate, but it costs the 27B about 4,800 more tokens per chat. c gets the same kind of note for free."
- ความหมาย: b แม่นพอกัน แต่จ่าย token เพิ่มราว 4,800 ต่อแชต ส่วน c ได้โน้ตแบบเดียวกันฟรี

**Q: Where does c still fail?**
A: "Mostly when System 1 is confidently wrong. Thai compliments were read as 'talk to a person' with 88 to 95 percent confidence, and the 27B followed the note and handed off. A confidence threshold cannot catch that. The 27B should double-check before a hand-off."
- ความหมาย: ส่วนใหญ่พลาดเมื่อ System 1 ผิดทั้งที่มั่นใจ ซึ่งเกณฑ์ความมั่นใจจับไม่ได้ ควรให้ 27B ตรวจก่อนส่งต่อ

**Q: Are the customers real?**
A: "No. The customers are scripted by the 27B and checked automatically: 88 of 90 scripts passed. Test 1 uses real sentences from the MASSIVE dataset."
- ความหมาย: ลูกค้าเป็นบทที่ 27B เขียนแล้วตรวจอัตโนมัติ ผ่าน 88/90 ส่วนทดสอบ 1 ใช้ประโยคจริงจาก MASSIVE

**Q: What does p mean?**
A: "McNemar's test. It only counts the stories where the two bots disagree, and asks how likely that split is if both bots were equally good. Below 0.05 means it is unlikely to be luck."
- ความหมาย: นับเฉพาะเรื่องที่สองบอทได้ผลต่างกัน แล้วดูว่าถ้าเก่งเท่ากันจะออกแบบนี้ได้บ่อยแค่ไหน ต่ำกว่า 0.05 = ไม่น่าใช่ความบังเอิญ

**For the paper only, not the slides:**
- the control without a note: 80/88, 12,266 tokens, measured wait 9.2 s, same-length 8.1 s
- the earlier versions (c-turn2 74/88, threshold 0.3 vs 0.7)
- the SHARDED results
