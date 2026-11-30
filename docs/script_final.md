# Final video script (casual), deck `docs/story_b_bi.html` + demo clip `promo/v9/demo_story_b_bi.mp4`

- **Length:** about 7:50 (limit 8:00). The time next to each slide is a guide.
- **Format:** each part has the English to say, then 🇹🇭 the Thai meaning below, so you can check it and edit.
- **Editing tip:** if a sentence feels hard to say, cut it shorter. The numbers matter more than the exact words.

---

## 1 · Title (0:15)

Hi everyone! This is StayOnGoal, a customer-support bot for Thai and English. It uses two models: a tiny one called System 1, and a big 27-billion one called System 2. The small one keeps a short note about what the customer wants, and the big one does the real work.

> 🇹🇭 สวัสดีครับ นี่คือ StayOnGoal บอทบริการลูกค้าภาษาไทยและอังกฤษ ใช้สองโมเดล: โมเดลจิ๋วชื่อ System 1 กับโมเดลใหญ่ 27B ชื่อ System 2 ตัวเล็กจดโน้ตสั้นๆ ว่าลูกค้าต้องการอะไร ตัวใหญ่เป็นคนทำงานจริง

---

## 2 · Problem (0:40)

So here's the problem. Real customers don't say everything at once. Look at this chat. The customer wants to change a flight, gives the booking code, then tells an old story that has nothing to do with it. And then, they change their mind and say: actually, cancel it. So the real goal at the end is to cancel R2004, not change the date.

We check two things. One: does the bot get lost? We count how many of 88 stories it gets exactly right. Two: is it worth it? We count how many tokens the big model uses, and how long the customer waits for each reply.

> 🇹🇭 ปัญหาคือ ลูกค้าจริงไม่ได้บอกทุกอย่างในทีเดียว ดูแชตนี้: ลูกค้าอยากเปลี่ยนเที่ยวบิน ให้รหัสจอง แล้วเล่าเรื่องเก่าที่ไม่เกี่ยว จากนั้นเปลี่ยนใจว่า "ยกเลิกเลยดีกว่า" เป้าหมายจริงตอนจบคือยกเลิก R2004 ไม่ใช่เปลี่ยนวัน
>
> เราวัดสองอย่าง: หนึ่ง บอทหลงไหม (นับว่าทำถูกกี่เรื่องจาก 88) สอง คุ้มไหม (นับ token ของโมเดลใหญ่ และเวลาที่ลูกค้ารอแต่ละข้อความ)

---

## 3 · Background (0:30)

Two papers got us started. Wray, Kirk and Laird say LLM agents don't really *hold on* to a goal. They just react to the last message. That's why we want a note. And Laban and his team found that when people give a request in pieces, LLMs get a lot worse: about 39 percent worse.

So our question is simple. The bot has to answer every message anyway. If we give the big model a short goal note every time, does it get lost less, and use fewer tokens? And who should write that note: the big model, or a tiny one?

> 🇹🇭 มีงานวิจัยสองชิ้นเป็นจุดเริ่มต้น Wray, Kirk และ Laird บอกว่า LLM agent ไม่ได้ "ยึด" เป้าหมายจริงๆ แค่ตอบสนองข้อความล่าสุด เราจึงอยากมีโน้ต ส่วน Laban และทีมพบว่าเมื่อคนบอกความต้องการเป็นชิ้นๆ LLM แย่ลงมาก ราว 39%
>
> คำถามของเราจึงง่ายๆ: บอทต้องตอบทุกข้อความอยู่แล้ว ถ้าเราให้โน้ตเป้าหมายสั้นๆ กับโมเดลใหญ่ทุกครั้ง มันจะหลงน้อยลงและใช้ token น้อยลงไหม และใครควรเป็นคนจดโน้ต: โมเดลใหญ่ หรือโมเดลจิ๋ว

---

## 4 · Idea (0:30)

The idea is: let each model do what it's good at. System 1 can't write sentences. It just picks one answer from a list and tells you how sure it is. But it's fast, and it costs zero LLM tokens. So we give it the note: what's the goal, what kind of message is this, and how sure it is.

The big model writes replies, uses tools and follows the rules. And if System 1 is less than 70 percent sure, the note just says "unsure", instead of guessing.

> 🇹🇭 แนวคิดคือให้แต่ละโมเดลทำสิ่งที่ถนัด System 1 เขียนประโยคไม่ได้ แค่เลือกคำตอบจากรายการ และบอกว่ามั่นใจแค่ไหน แต่มันเร็วและไม่เสีย token ของ LLM เลย เราจึงให้มันจดโน้ต: เป้าหมายคืออะไร ข้อความนี้เป็นแบบไหน และมั่นใจแค่ไหน
>
> โมเดลใหญ่เป็นคนเขียนคำตอบ ใช้เครื่องมือ และทำตามกฎ ถ้า System 1 มั่นใจไม่ถึง 70% โน้ตจะเขียนแค่ "ไม่แน่ใจ" แทนการเดา

---

## 5 · Test 1 (0:40)

First test: can the tiny model tell what someone wants from just one sentence? We used 1,200 real sentences in Thai and English. System 1 alone got 1,034 right. The big model alone got 1,018.

Then we let them work together: System 1 answers first, and only asks the big model when it's not sure. That only happened for 16 percent of sentences, and together they got 1,045 right. That's more than the big model alone, and p is 0.002, so it's not luck. Plus the big model's tokens per sentence went from 340 down to 53.

> 🇹🇭 ทดสอบแรก: โมเดลจิ๋วรู้ไหมว่าลูกค้าต้องการอะไรจากประโยคเดียว เราใช้ 1,200 ประโยคจริงทั้งไทยและอังกฤษ System 1 ตัวเดียวถูก 1,034 โมเดลใหญ่ตัวเดียวถูก 1,018
>
> แล้วให้ทำงานร่วมกัน: System 1 ตอบก่อน ถามโมเดลใหญ่เฉพาะตอนไม่แน่ใจ ซึ่งเกิดแค่ 16% ของประโยค ร่วมกันถูก 1,045 มากกว่าโมเดลใหญ่ตัวเดียว ค่า p = 0.002 คือไม่ใช่ความบังเอิญ และ token ของโมเดลใหญ่ต่อประโยคลดจาก 340 เหลือ 53

---

## 6 · Data (0:30)

For full conversations we have 88 stories from an online shop and an airline, adapted from tau-bench and ABCD. Each story has a correct answer: the exact actions the bot should do. We use the noisy version: the customer talks piece by piece, and adds four side messages, like "sorry, someone's at the door". Those never change the right answer.

> 🇹🇭 สำหรับบทสนทนาเต็ม เรามี 88 เรื่องจากร้านค้าออนไลน์และสายการบิน ดัดแปลงจาก tau-bench และ ABCD แต่ละเรื่องมีเฉลย คือการกระทำที่บอทควรทำ เราใช้แบบ NOISY: ลูกค้าพูดทีละส่วน และแทรกข้อความข้างเคียง 4 ข้อความ เช่น "ขอโทษ มีคนมาหน้าบ้าน" ซึ่งไม่เปลี่ยนเฉลย

---

## 7 · Test 2 · Method (0:40)

Test two. In real life you never know when the customer is done typing, so the big model has to answer every single message. We compare three bots:
- Bot **a** has no note. The big model reads the whole chat and figures out the goal by itself.
- Bot **b**: the big model writes its own note first. That costs extra tokens.
- Bot **c**: System 1 writes the note, for free.

The note helps in two ways. The big model knows the goal right away, and it reads less: it only sees the rules and tools for that kind of request.

> 🇹🇭 ทดสอบที่สอง ในชีวิตจริงเราไม่รู้ว่าลูกค้าพิมพ์จบเมื่อไหร่ โมเดลใหญ่จึงต้องตอบทุกข้อความ เราเทียบสามบอท:
> - บอท **a** ไม่มีโน้ต โมเดลใหญ่อ่านทั้งแชตแล้วคิดเป้าหมายเอง
> - บอท **b** โมเดลใหญ่จดโน้ตเองก่อน ซึ่งเสีย token เพิ่ม
> - บอท **c** System 1 จดโน้ตให้ฟรี
>
> โน้ตช่วยสองทาง: โมเดลใหญ่รู้เป้าหมายทันที และอ่านน้อยลง เพราะเห็นแค่กฎและเครื่องมือของคำขอแบบนั้น

---

## 8 · Test 2 · Result (0:50)

Here's what we got.
- **Accuracy:** a and b both got 80 out of 88, and c got 77. That gap is small. The test says there's no real difference, p is 0.51.
- **Tokens:** c is the cheapest, 85 percent of a and only 70 percent of b.
- **Waiting time:** if every bot wrote answers of the same length, c is about as fast as b and a bit faster than a. But in real measured time, a is still the fastest, because it naturally writes shorter answers.

So against the rules we set before the test, c passes against b, and doesn't pass against a, only because of the real waiting time.

> 🇹🇭 ผลที่ได้:
> - **ความแม่น:** a และ b ได้ 80 จาก 88 ส่วน c ได้ 77 ห่างกันนิดเดียว และทางสถิติไม่มีความต่างจริง (p = 0.51)
> - **token:** c ถูกที่สุด ใช้ 85% ของ a และแค่ 70% ของ b
> - **เวลารอ:** ถ้าทุกบอทตอบยาวเท่ากัน c เร็วพอๆ กับ b และเร็วกว่า a นิดหน่อย แต่เวลาที่วัดจริง a ยังเร็วสุด เพราะปกติมันตอบสั้นกว่า
>
> เทียบกับเกณฑ์ที่เราตั้งไว้ก่อนทดสอบ: c ผ่านเมื่อเทียบกับ b และไม่ผ่านเมื่อเทียบกับ a เพราะเวลารอจริงข้อเดียว

---

## 9 · Test 2 · Why (0:30)

Why these numbers?
- **Tokens:** b pays the big model about 4,800 tokens per chat just to write its note. c gets the same kind of note for free.
- **Time:** for the big model, writing is slow and reading is cheap: 41 milliseconds to write one token, but 0.09 to read one. So the length of the answer decides the speed.
- **Tools:** with a note, failed or repeated tool calls dropped a lot: from 94 for a, to 8 for b and 15 for c.

> 🇹🇭 ทำไมตัวเลขเป็นแบบนี้:
> - **token:** b จ่ายให้โมเดลใหญ่ราว 4,800 token ต่อแชต แค่เพื่อจดโน้ต ส่วน c ได้โน้ตแบบเดียวกันฟรี
> - **เวลา:** สำหรับโมเดลใหญ่ การเขียนช้า การอ่านถูก เขียน 1 token ใช้ 41 มิลลิวินาที แต่อ่านแค่ 0.09 ความยาวคำตอบจึงเป็นตัวกำหนดความเร็ว
> - **เครื่องมือ:** พอมีโน้ต การเรียกเครื่องมือแล้ว error หรือเรียกซ้ำลดลงมาก จาก 94 ครั้งของ a เหลือ 8 ของ b และ 15 ของ c

---

## 10 · What we learned (0:25)

So what did we learn? System 1 is really good at reading what someone wants from one sentence. And it can keep the goal note for the big model, for free, with about the same accuracy. It doesn't beat having no note on everything. And here's its weak spot: sometimes it's sure, and still wrong. It read Thai compliments as "I want to talk to a person", with about 90 percent confidence. Next, we'd let the big model double-check the note before handing off a customer.

> 🇹🇭 เราได้เรียนรู้อะไร System 1 เก่งมากในการอ่านว่าคนต้องการอะไรจากประโยคเดียว และจดโน้ตเป้าหมายให้โมเดลใหญ่ได้ฟรี โดยแม่นพอๆ กัน แต่ยังไม่ชนะการไม่มีโน้ตในทุกด้าน และจุดอ่อนของมันคือ บางครั้งมั่นใจแต่ผิด มันอ่านคำชมภาษาไทยเป็น "อยากคุยกับคน" ด้วยความมั่นใจราว 90% ขั้นต่อไปเราจะให้โมเดลใหญ่ตรวจโน้ตอีกรอบก่อนส่งต่อลูกค้าให้เจ้าหน้าที่

---

## 11 · Demo clip (1:23), play `demo_story_b_bi.mp4`

A new message appears every 7 seconds. Read each line when its time comes; if you finish early, just pause.

| Time | Say |
|---|---|
| 0:00 | "Let's see one real Thai chat. All three bots get the exact same messages." |
| 0:07 | "The customer wants to complain about check-in. Everyone asks for details." |
| 0:14 | "Now a side message, an old story. The notes in b and c still say: complaint." |
| 0:21 | "Here's the booking number." |
| 0:28 | "And the date. Details come in bit by bit, just like real customers." |
| 0:35 | "Small talk: someone's at the door. Everyone just waits." |
| 0:42 | "Now watch bot a. It saves a *compliment* for this old story. That's wrong. b and c see 'old story' and leave it alone." |
| 0:49 | "Here's the real complaint. a files it twice. b and c file it once." |
| 0:56 | "And a hands the chat to a human, which wasn't needed. b and c just pass it on." |
| 1:03 | "The right answer is one complaint. So a fails, and b and c get it right." |
| 1:10 | "And look at the cost: c used the fewest big-model tokens, because System 1 writes its note for free." |
| 1:18 | "That's one example. The 88-story totals are on the result slide." |

> 🇹🇭
> - 0:00 มาดูแชตภาษาไทยจริงหนึ่งเรื่อง ทั้งสามบอทได้ข้อความเดียวกันเป๊ะ
> - 0:07 ลูกค้าอยากร้องเรียนเรื่องเช็กอิน ทุกบอทถามรายละเอียด
> - 0:14 ข้อความแทรก เป็นเรื่องเก่า โน้ตของ b และ c ยังเขียนว่า "ร้องเรียน"
> - 0:21 เลขการจอง
> - 0:28 และวันที่ รายละเอียดมาทีละนิดเหมือนลูกค้าจริง
> - 0:35 คุยเล่น มีคนมาหน้าบ้าน ทุกบอทรอ
> - 0:42 ดูบอท a: มันบันทึก "คำชม" จากเรื่องเก่านี้ ซึ่งผิด ส่วน b และ c เห็นว่าเป็นเรื่องเก่าเลยไม่ทำอะไร
> - 0:49 ร้องเรียนจริงมาแล้ว a บันทึกซ้ำสองครั้ง b และ c บันทึกครั้งเดียว
> - 0:56 a ส่งแชตให้เจ้าหน้าที่ทั้งที่ไม่จำเป็น b และ c แค่ส่งเรื่องต่อ
> - 1:03 คำตอบที่ถูกคือบันทึกร้องเรียน 1 ครั้ง a ผิด b และ c ถูก
> - 1:10 ดูค่าใช้จ่าย: c ใช้ token ของโมเดลใหญ่น้อยสุด เพราะ System 1 จดโน้ตให้ฟรี
> - 1:18 นี่คือตัวอย่างเดียว ผลรวม 88 เรื่องอยู่ในสไลด์ผล

---

## 12 · Why it is cognitive (1:00)

Last thing: why do we call this cognitive? Because it works like a good service agent with a notepad, not like a chatbot that rereads everything.
- A good agent listens and jots down what you want. That's System 1, the fast thinking part of the dual-process idea.
- They stick to your goal, and only change it when you really change your mind. That's commitment and reconsideration.
- They think hard and act only when needed. That's System 2, the big model using tools under the rules.
- When they're not sure, they say "I'm not sure" instead of guessing. That's metacognition.
- They follow company rules, and hand you to a person when the rules say so. That's neuro-symbolic, with a human in the loop.
- And every decision is written down, so we can explain why it acted. That's explainable AI.

Thanks for watching!

> 🇹🇭 สุดท้าย ทำไมเราเรียกว่าระบบ cognitive เพราะมันทำงานเหมือนพนักงานบริการที่ดีที่มีสมุดจด ไม่ใช่แชตบอทที่อ่านทุกอย่างใหม่ทุกครั้ง
> - พนักงานที่ดีฟังแล้วจดว่าเราต้องการอะไร คือ System 1 ส่วนคิดเร็วในแนวคิด dual-process
> - ยึดเป้าหมายของเรา และเปลี่ยนเมื่อเราเปลี่ยนใจจริงเท่านั้น คือ commitment and reconsideration
> - คิดหนักและลงมือเมื่อจำเป็น คือ System 2 โมเดลใหญ่ที่ใช้เครื่องมือตามกฎ
> - ไม่แน่ใจก็บอกว่าไม่แน่ใจ แทนการเดา คือ metacognition
> - ทำตามกฎบริษัท และส่งต่อให้คนเมื่อกฎบอก คือ neuro-symbolic และ human-in-the-loop
> - ทุกการตัดสินใจถูกบันทึกไว้ อธิบายได้ว่าทำไม คือ explainable AI (XAI)
>
> ขอบคุณที่รับชมครับ

---

## Words that might be hard to say (and simpler options)

| Word | Simpler way to say it | ความหมาย |
|---|---|---|
| significant difference | "a real difference" | ความต่างที่ไม่ใช่ความบังเอิญ |
| McNemar's test | "a statistics test for paired results" (or skip the name) | การทดสอบทางสถิติแบบจับคู่ |
| metacognition | "knowing when you're not sure" | รู้ตัวว่าตัวเองไม่แน่ใจ |
| neuro-symbolic | "a model plus clear written rules" | โมเดล + กฎที่เขียนชัดเจน |
| commitment and reconsideration | "sticking to a goal, and changing it only for a good reason" | ยึดเป้าหมาย และเปลี่ยนเมื่อมีเหตุผลจริง |
| tokens | "the amount of text the big model reads and writes" | ปริมาณข้อความที่โมเดลอ่านและเขียน |
