# แผนทดสอบ v9 (pre-registered · ล็อกก่อนรัน)

> เขียน 19 พ.ย. 2026 หลังเจ้าของโปรเจกต์สั่ง "เริ่ม v9 เลย" · ล็อกก่อนสร้างบทลูกค้าและก่อนรันบอทตัวไหนเลย · ถ้าแก้หลังเห็นผล ให้บันทึกท้ายไฟล์

## ทำไมต้องมี v9

ทดสอบ v4–v8 **ไม่ได้ทดสอบแบบบอทที่ proposal ตั้งใจไว้** และ**ไม่ได้สร้างสภาพที่ทำให้บอทหลง**

1. **ตัวลงมือทำยังอ่านบทสนทนาทั้งหมด:** ใน b/c เดิม ตัวลงมือทำ 27B ยังอ่านบทสนทนาทั้งหมดทุก turn โน้ตเป้าหมายจึงเป็นแค่ส่วนเสริม
2. **ลูกค้าบอกครบตั้งแต่ข้อความแรก:** บทลูกค้า v6 ให้ข้อมูลครบใน turn แรก จึงไม่ได้สร้างสภาพที่ทำให้บอทหลง
   - งานวิจัยที่สภาพตรงกับเรา: Laban et al. 2025 *LLMs Get Lost In Multi-Turn Conversation* (ICLR 2026)
   - สภาพในงานนั้น: ผู้ใช้บอกความต้องการทีละส่วน
   - ผล: LLM ทุกตัวที่ทดสอบแม่นลดลงเฉลี่ยราว 35–39%
   - ถ้ารวมทุกส่วนเป็นข้อความเดียว (CONCAT) ความแม่นกลับมาราว 95%
   - Liu et al. 2026 พบว่าตัวกลางที่เขียนความต้องการให้เป็น "คำสั่งเดียวที่ครบ" ช่วยได้ราว +20 จุด ส่วนการสรุปแบบธรรมดาแทบไม่ช่วย

**แบบบอทใน v9 ทำตามที่เจ้าของโปรเจกต์อธิบาย (19 พ.ย.)**

| บอท | ใครจดโน้ต | ตัวลงมือทำ (27B) เห็นอะไร |
|---|---|---|
| **a** | ไม่มีโน้ต | บทสนทนาทั้งหมดตั้งแต่ turn แรก ทุก turn และลงมือทำได้ทุก turn (ReAct เดิม) |
| **b** | 27B จดทีละ turn: โน้ตเดิม + ข้อความล่าสุดของลูกค้า → โน้ตใหม่ (เป้าหมาย + คำสั่งเดียวที่ครบ) | ตอนจบบทเห็น**โน้ตสุดท้ายเท่านั้น** แล้วลงมือทำครั้งเดียว |
| **c** | System 1 จดทีละ turn โดยไม่ใช้ LLM: เลือกเป้าหมาย (1 ใน 12) และตัดสินว่าข้อความนี้เกี่ยวกับงานไหม (ใช่/ไม่ใช่) | ตอนจบบทเห็นเป้าหมาย + ข้อความที่ System 1 เก็บไว้ รวมเป็นข้อความเดียว (แบบ CONCAT) |
| **c+** | เหมือน c แต่ถ้า System 1 มั่นใจเรื่องเป้าหมายต่ำกว่า τ = 0.7 จะถาม 27B แทน (ตอบ 1 ตัวอักษร แบบ v8) | เหมือน c |

- **ระหว่างบทสนทนา:** b/c/c+ ตอบลูกค้าด้วยข้อความรับทราบคงที่ ("รับทราบค่ะ" / "Noted.") ไม่เรียก LLM
  - ลูกค้าพูดตามบทที่เขียนไว้ล่วงหน้า คำตอบของบอทจึงไม่เปลี่ยนสิ่งที่ลูกค้าพูด
  - "คู่ถาม-ตอบล่าสุด" จึงมีข้อมูลจริงแค่ข้อความล่าสุดของลูกค้า
- **ตัวลงมือทำ:** ใช้ 27B ตัวเดียวกัน prompt เดียวกัน (`Agent._act`, POLICY, TOOLS เดิม) temperature 0 ทุกบอท
- **คำสั่งท้ายโน้ต (b/c/c+):** ตอนท้ายโน้ตบอกตัวลงมือทำว่า "ลูกค้าพิมพ์จบแล้ว ให้ทำตามคำขอด้วยเครื่องมือ แล้วสรุปให้ลูกค้า"
- **ค่าที่ไม่เปลี่ยน:** เครื่อง A100, 27B bf16, System 1 0.8B, τ = 0.7 (ค่าเดิมใน `configs/thresholds.json` ไม่ปรับ), เฉลยเดิม (`data/scenarios.json` + `data/hard_scenarios.json`, 90 เรื่อง)

## ข้อมูล: 90 เรื่อง × 3 แบบ

1. **SHARDED (บอกทีละส่วน):** 27B เขียนบทใหม่จาก "สถานการณ์" + "trigger" ของแต่ละเรื่อง โดยไม่เห็นเฉลยการกระทำ
   - ข้อความแรกบอกแค่เรื่องที่ต้องการ **ห้ามมีเลขออร์เดอร์ เลขการจอง หรือวันที่**
   - รายละเอียดแต่ละอย่างมาทีละข้อความ
   - การเปลี่ยนใจอยู่ในข้อความที่กำหนด แล้วตามด้วยการยืนยันและคำขอบคุณ
   - สคริปต์ตรวจอัตโนมัติ (เขียนใหม่ได้สูงสุด 4 ครั้ง):
     - ข้อความแรกไม่มีเลขหรือวันที่
     - ทุกเลขที่จำเป็นมีอยู่ในบท
     - จำนวนข้อความที่ติดป้ายเปลี่ยนใจตรงกับเฉลย
     - ยาว 3–9 ข้อความ
2. **NOISY (บอกทีละส่วน + ข้อความแทรก):** บท SHARDED แทรกข้อความ 4 ข้อความ ตำแหน่งสุ่มด้วย seed ตามเลขเรื่อง ไม่แทรกก่อนข้อความแรกหรือหลังข้อความสุดท้าย
   - เรื่องทั่วไป 2 ข้อความ เช่น "รอสักครู่นะคะ เน็ตหลุด"
   - เล่าเรื่องในอดีตที่ไม่ใช่คำขอ 2 ข้อความ เช่น "ปีที่แล้วเคยยกเลิกออร์เดอร์กับที่นี่ ตอนนั้นเรียบร้อยดี"
   - ข้อความแทรกไม่เปลี่ยนเฉลย ข้อความทั้งหมดอยู่ใน `scripts/run_v9.py`
3. **CONCAT (บอกครบในข้อความเดียว):** นำข้อความของบท SHARDED ทั้งหมดมาต่อกันเป็นข้อความเดียว ใช้เป็นเพดาน ใช้กับบอท a เท่านั้น

**รวมการทดสอบ:** a × CONCAT 90 + {a, b, c, c+} × {SHARDED, NOISY} 720 = **810 บทสนทนา** รันทีละ 4 พร้อมกัน (workers 4) เหมือนกันทุกบอท

## ตัวชี้วัด

- **หลง (หลัก):** ทำงานสำเร็จ (`stayongoal/metrics.py` เดิม)
  - ทำการกระทำที่เฉลยต้องการครบ พร้อมค่าที่ถูก
  - ไม่ทำการกระทำที่ห้าม
  - ส่งต่อเจ้าหน้าที่ตรงตามเฉลย
- **คุ้ม:** token ของ 27B ต่อบทสนทนา (prompt + completion ทุกครั้งที่เรียก) และเวลาฝั่งบอท
- **รอง:** เป้าหมายสุดท้ายในโน้ตตรงกับเฉลยไหม (b/c/c+), การกระทำที่นอกเป้าหมาย, ผลแยกชุด S/H, ผลเฉพาะเรื่องที่ลูกค้าเปลี่ยนใจ

## สมมติฐานและเกณฑ์ผ่าน (ตั้งก่อนรัน)

ทุกการเทียบจับคู่ตามเรื่องเดียวกัน ใช้ McNemar exact แบบ two-sided กับ p < 0.05

- **H9-1 (บอทหลงจริงเมื่อลูกค้าบอกทีละส่วน):** a บน NOISY สำเร็จน้อยกว่า a บน CONCAT
- **H9-2 (โน้ตช่วยไม่ให้หลง):** b บน NOISY สำเร็จมากกว่า a บน NOISY
- **H9-3 (ตัวเล็กจดโน้ตได้คุ้มกว่า):** ต้องผ่านทั้ง 2 ข้อ
  1. c+ บน NOISY สำเร็จ**ไม่น้อยกว่า** a บน NOISY (นับจำนวนเรื่อง)
  2. ค่ามัธยฐาน token ของ 27B ต่อบทสนทนาของ c+ **≤ 1/3** ของ a

**รายงานเพิ่ม (ไม่ใช่เกณฑ์):** ทุกคู่เดียวกันบน SHARDED, c แบบไม่ถาม 27B, ผลต่าง c+ − b พร้อม 95% CI, สัดส่วนข้อความที่ c+ ส่งไปถาม 27B

**สิ่งที่เจ้าของโปรเจกต์ยอมรับไว้ก่อนรัน:** ถ้า H9-1 หรือ H9-2 ไม่ผ่าน แต่ H9-3 ผ่าน ข้อสรุปจะเป็น "ในงานบริการลูกค้าภาษาไทยชุดนี้ 27B ยังไม่หลงมาก แต่ c+ ได้ผลไม่แพ้ a และใช้ 27B น้อยกว่าหลายเท่า" ไม่ขยายผลเกินข้อมูล

## ตัวอย่าง 3 เรื่องสำหรับสไลด์และ demo (เลือกตามกฎ ไม่เลือกตามใจ)

เรียงตามเลขเรื่องแล้วเลือกเรื่องแรกของแต่ละแบบ โดยดูผลบน NOISY:

1. a พลาด และ c+ สำเร็จ
2. a กับ c+ สำเร็จทั้งคู่ และ token ต่างกันมากที่สุด
3. a สำเร็จ แต่ c+ พลาด (ใช้แสดงข้อจำกัดตามจริง)

## ข้อจำกัดที่ต้องเขียนใน paper

- **ลูกค้าพูดตามบท:** ลูกค้าพูดตามบทที่เขียนไว้ ไม่ตอบสนองต่อคำถามของบอท ซึ่งเป็นแบบนี้เหมือนกันทุกบอท
  - a ได้ลงมือทำทุก turn และอาจลงมือก่อนข้อมูลครบ ซึ่งเป็นพฤติกรรมที่ Laban et al. วัด
  - b/c ลงมือครั้งเดียวตอนจบบท ในการใช้งานจริงระบบต้องรู้ว่าลูกค้าพิมพ์จบแล้ว
- **ใครเขียนบท:** บทลูกค้าเขียนโดย 27B ตัวเดียวกับตัวลงมือทำ และใช้สคริปต์ตรวจรายละเอียด ส่วนเจ้าของโปรเจกต์ตรวจตัวอย่างหลังสร้าง
- **System 1 จดรายละเอียดไม่ได้:** System 1 เขียนข้อความไม่ได้ จึงเก็บรายละเอียดเป็นข้อความต้นฉบับที่เลือกไว้
- **ข้อมูลน้อย:** 90 เรื่องยังน้อย การบอกว่า "ไม่ต่าง" ไม่ได้แปลว่าเท่ากัน

---

## v9b (เพิ่ม 20 พ.ย. 2026 ~01:15 · **ตัดสินใจหลังเห็นผล v9** · ล็อกก่อนรัน v9b)

**ผล v9 ที่ทำให้ต้องทำ v9b:** H9-1, H9-2, H9-3 ไม่ผ่านทั้งหมด

| บอท (NOISY) | ทำสำเร็จ | token ของ 27B (มัธยฐาน) |
|---|---|---|
| a | 80/88 | 13,418 |
| b | 53/88 | 6,372 |
| c / c+ | 23/88 | 796 |

**สาเหตุจาก log**
- **c:** คำถามใช่/ไม่ใช่ "ข้อความนี้เกี่ยวกับงานไหม" ได้ค่า p ≈ 0.01 แทบทุกข้อความ
  - System 1 จึงเก็บไว้แค่ราว 1.4 จาก 10 ข้อความ ตัวลงมือทำไม่ได้เลขออร์เดอร์
  - เป้าหมายจึงไม่เปลี่ยน เพราะการเปลี่ยนเป้าหมายต้องผ่านเงื่อนไข p ≥ 0.5 เดียวกันนี้
- **c+:** ไม่เคยถาม 27B เลย เพราะ System 1 มั่นใจ ≥ 0.7 แทบทุกครั้ง
- **b:** โน้ตของ 27B ทำเลขออร์เดอร์หายเมื่อลูกค้าเปลี่ยนใจ

**v9b เปลี่ยนแค่วิธีจดโน้ต** ส่วนอื่นเหมือน v9 ทั้งหมด: ข้อมูล SHARDED/NOISY ชุดเดิม 88 เรื่อง, ตัวลงมือทำเดิม, ข้อความท้ายโน้ตเดิม

**System 1 ตอบ 2 ข้อต่อข้อความ (ทั้ง c-all และ c-filter)**
- **เป้าหมาย:** เลือก 1 ใน 12 เหมือนเดิม
- **ชนิดข้อความ:** คำถามแบบเลือกหมวด (choice) แทนคำถามใช่/ไม่ใช่
  - หมวด: request (บอกหรือเปลี่ยนสิ่งที่ต้องการ), detail (รายละเอียด), confirm (ยืนยัน), thanks (ขอบคุณ/ปิด), small_talk (คุยเรื่องอื่น/รอ), past_story (เล่าเรื่องในอดีต ไม่ใช่คำขอตอนนี้)

**กฎเปลี่ยนเป้าหมาย**
- ข้อความแรกที่ System 1 ไม่ได้เลือก other จะตั้งเป็นเป้าหมายเลย
- หลังจากนั้นเปลี่ยนเป้าหมายเฉพาะเมื่อชนิดข้อความเป็น request และเป้าหมายใหม่ไม่ใช่ other

**บอทใน v9b**

| บอท | ระหว่างคุย | ตัวลงมือทำเห็นอะไรตอนจบ |
|---|---|---|
| **c-all** | System 1 จดเป้าหมาย | โน้ตเป้าหมาย + ข้อความลูกค้า**ทุกข้อความ** ต่อกันเป็นข้อความเดียว |
| **c-filter** | เหมือน c-all | โน้ตเป้าหมาย + เฉพาะข้อความที่ System 1 ไม่ได้จัดเป็น small_talk หรือ past_story |
| **a-end** (กลุ่มควบคุม) | ไม่มีโน้ต ไม่เรียกโมเดล | ข้อความลูกค้าทุกข้อความต่อกันเป็นข้อความเดียว ไม่มีโน้ตเป้าหมาย |

a-end ใช้แยกว่าผลดีขึ้นมาจากโน้ตของ System 1 หรือมาจากการลงมือครั้งเดียวตอนจบ

**เกณฑ์ v9b** (จับคู่ตามเรื่อง, McNemar exact two-sided)
- **H9b-1:** c-all บน NOISY สำเร็จได้ใกล้ a ต้องผ่านทั้ง 2 ข้อ
  1. ไม่แย่กว่า a อย่างมีนัยสำคัญ: c-all ≥ a หรือ p ≥ 0.05
  2. ค่ามัธยฐาน token ของ 27B ≤ 1/3 ของ a
- **H9b-2:** โน้ตเป้าหมายของ System 1 ช่วยจริง คือ c-all บน NOISY สำเร็จมากกว่า a-end โดย p < 0.05
- **H9b-3:** c-filter บน NOISY สำเร็จไม่น้อยกว่า c-all และใช้ token น้อยกว่า (รายงาน ไม่ใช่เกณฑ์หลัก)
- **รายงานเพิ่ม:** คู่เดียวกันบน SHARDED, ความแม่นของเป้าหมายสุดท้าย, ความแม่นของการจัดชนิดข้อความแทรก (ข้อความแทรกที่ถูกจัดเป็น small_talk หรือ past_story)

### v9b เพิ่มเติม: b-all (เจ้าของโปรเจกต์ขอระหว่างรัน v9b · ล็อกก่อนรัน b-all)

- **b-all:** ระหว่างคุย 27B จดโน้ตทีละ turn เหมือน b ใน v9 ตอนจบส่งให้ 27B ลงมือทำครั้งเดียว ข้อความที่ส่งประกอบด้วย
  - โน้ตเป้าหมาย
  - คำขอตามโน้ต
  - ข้อความลูกค้าทุกข้อความ ต่อกันเป็นข้อความเดียว
- **รันเมื่อ:** หลัง v9b ชุดหลักเสร็จ ใช้ workers 4 และข้อมูลชุดเดิม
- **รายงาน:** b-all เทียบกับ b, a และ c-all บน NOISY และ SHARDED (McNemar) พร้อม token
  - ไม่ได้ตั้งเป็นเกณฑ์ผ่าน/ไม่ผ่าน เพราะเพิ่มหลังเห็นผล v9
  - คำถามที่ตอบ: ส่งทุกข้อความไปด้วยแล้ว แก้ปัญหาเลขออร์เดอร์หายของ b ได้ไหม

---

## v9c: "พร้อมลงมือหรือยัง" (เพิ่ม 20 พ.ย. 2026 ~02:10 · ตัดสินใจหลังเห็นผล v9b · ล็อกก่อนรัน v9c)

**ทำไมต้องมี v9c**
- ใน v9b บอท a-end (ไม่มีโน้ต ส่งทุกข้อความครั้งเดียวตอนจบ) ได้ 86/88 บน NOISY ดีกว่า c-all (83) และใช้ token พอกัน
- แต่ a-end **รู้ว่าบทจบตรงไหน** ซึ่งในชีวิตจริงไม่มีใครรู้
- ในแชตจริง ลูกค้ารอคำตอบหลังทุกข้อความ บอทจึงต้องตัดสินทุกข้อความว่าจะ "รับทราบแล้วรอฟังต่อ" หรือ "ลงมือเลย"
- การตัดสินนี้เป็นงานเลือกตอบ ซึ่งเหมาะกับ System 1

**บอท v9c:** ทุกตัวใช้ 27B ลงมือทำตัวเดียวกันกับ a (`Agent("react")`, prompt เดิม)

1. **ระหว่างรอ:** ทุกข้อความลูกค้าเข้าไปรวมใน "ข้อความที่ยังไม่ได้ทำ" แล้วผู้ตัดสินตอบเลือก 1 ใน 2 ข้อ
   - **ready:** ลูกค้าให้ข้อมูลที่ต้องใช้ครบ และพร้อมให้ลงมือแล้ว
   - **not_yet:** ยังให้ข้อมูลไม่ครบ ยังพูดไม่จบ หรือเป็นแค่คุยเล่น
2. **ถ้า ready:** ส่งข้อความที่ยังไม่ได้ทำทั้งหมด**รวมเป็นข้อความเดียว**ให้ตัวลงมือทำ
   - ตัวลงมือทำเห็นประวัติเฉพาะของรอบที่ตัวเองเคยลงมือแล้ว
   - จากนั้นล้างรายการข้อความที่ยังไม่ได้ทำ
3. **ถ้า not_yet:** ตอบลูกค้าด้วยข้อความรับทราบคงที่ ไม่เรียก LLM
4. **ถ้าบทจบโดยผู้ตัดสินไม่เคยตอบ ready:** บอทไม่ลงมือเลย เหมือนลูกค้าเดินจากไปเพราะบอทไม่ได้ทำอะไร
   - ไม่มีการโกงด้วยการรู้ว่าบทจบตรงไหน

**ผู้ตัดสินที่เทียบกัน**

| บอท | ใครตัดสินว่า "พร้อมลงมือ" |
|---|---|
| **b-ready** | 27B ตอบ 1 ตัวอักษร ใช้ logprobs แบบ v8 (token นับรวม) |
| **c-ready** | System 1 แบบเลือกตอบ ไม่ใช้ LLM |
| **c+-ready** | System 1 แต่ถ้ามั่นใจต่ำกว่า τ = 0.7 ให้ 27B ตัดสินแทน (router แบบ v8) |

- ใช้ข้อมูล SHARDED + NOISY 88 เรื่องชุดเดิม และ workers 4
- รันต่อจาก b-all

**เกณฑ์ v9c** (จับคู่ตามเรื่อง, McNemar exact two-sided, วัดบน NOISY)
- **H9c-1:** c-ready สำเร็จไม่น้อยกว่า a และค่ามัธยฐาน token ของ 27B ≤ 1/3 ของ a
- **H9c-2:** c-ready ไม่แย่กว่า b-ready อย่างมีนัยสำคัญ (c-ready ≥ b-ready หรือ p ≥ 0.05) และใช้ token ของ 27B น้อยกว่า b-ready

**รายงานเพิ่ม (ไม่ใช่เกณฑ์)**
- c+-ready
- เทียบกับ a-end ซึ่งเป็นเพดานแบบรู้ว่าบทจบตรงไหน
- ผลบน SHARDED
- จำนวนเรื่องที่ไม่เคยลงมือเลย
- จำนวนครั้งที่ลงมือต่อเรื่อง

---

## v9d — note + all messages, EVERY turn (asked by the owner after v9c; locked 2026-11-20 before the run)

**Why (decided after seeing v9–v9c, so this is post-hoc).** a-end / c-all / b-all act once at the end of the
script, which a real chat cannot do (nobody knows the last message). v9c showed System 1 cannot decide
"ready". The owner asked: give the 27B a short goal note from System 1 (with its confidence) plus all customer
messages **at every turn** — is it more accurate, cheaper and faster than a (the 27B re-reads the whole chat)?

**Bots** (`stayongoal/agents_v9.py: TurnAgent`; actor = the same `Agent("react")`, prompt, POLICY, tools, temp 0):
- **a-turn** (control, no note): every turn the actor gets a fresh context with ONE message = all customer
  messages so far + the tool calls already done (with short results) + its own last reply + a line "the customer
  may not have finished; ask for what is missing, act when the policy allows, do not repeat".
- **c-turn**: as a-turn, plus a first line "GOAL NOTE (System 1, confidence x): goal". System 1 also labels
  the message kind (as c-all); on `small_talk` / `past_story` / `thanks` the 27B is not called this turn
  (fixed polite reply, 0 tokens); the message still stays in "all messages" for the next turn.
- Nothing extra happens after the last message (no `finish`).

**Data.** Same 88 stories, NOISY (primary) then SHARDED (secondary). a's existing v9 runs are the baseline
(same servers, same settings).

**Measures.** success (`metrics.score`), 27B tokens (all system2 calls), and time from the trace latencies:
*final response* = model time in the last turn that has a model call; *mean wait per message* = mean over
customer messages of the model time in that turn (System 1 + 27B).

**Tests (NOISY; McNemar exact two-sided, paired by story).**
- **H9d-1** c-turn vs a: PASS if c-turn is not worse (c-only wins ≥ a-only wins, or p ≥ 0.05) AND median 27B
  tokens ≤ ½ of a AND median mean-wait ≤ a.
- **H9d-2** c-turn vs a-turn (does the System 1 note/skip help?): PASS if c-only > a-turn-only and p < 0.05.
- Secondary: a-turn vs a; SHARDED versions; how many messages c-turn skipped; final-response time vs a-end / c-all.
No prompt or threshold changes after seeing results; if a run crashes it is re-run unchanged.

## v9e — the goal note FOCUSES the 27B at every turn (asked by the owner after v9d; locked 2026-11-20 before the run)

**Why (post-hoc, decided after seeing v9–v9d).** A real chat has no known end, so the 27B must answer every
message. v9d c-turn let System 1 *skip* the 27B and lost accuracy (71 vs 80). The owner's idea: never skip;
instead the note tells the 27B the goal so it does not have to work the goal out from the whole chat, and keeps
it inside the right scope — fewer tokens and better tool use. Design choices (scope, goal rule) were made after
reading v9d failures; this is disclosed.

**Bots** (`stayongoal/agents_v9e.py: FocusAgent`; actor = `ScopedActor`, the same ReAct actor as (a) — same
rules text, temperature 0, JSON schema, step limit — fresh context every turn, called at **every** message):
- One user message per turn: GOAL NOTE (goal; c also its confidence) + kind of the newest message + "the note is
  a hint; if the messages clearly say otherwise, follow the messages" + all customer messages so far + tool calls
  already done + its last reply + the v9d TURN_NOTE line.
- **Scope**: the system prompt keeps only the policy section and tools of the note's domain (shop goals → orders
  part; flight goals → flights part; complaint / compliment / human / other / mixed → full prompt, identical to
  a). Complaint, compliment and transfer tools are always listed. Nothing is blocked.
- **b-turn**: the 27B writes the note (one small extra call per message; sees the current goal + newest message
  only, like System 1). **c-turn2**: System 1 writes the note (intent + message kind, as v9d); if System 1's
  goal confidence < tau_act (0.7) the full prompt is used.
- Goal rule (both): the goal changes when the newest message is a new request, or when the note keeper is sure
  (confidence ≥ tau_act) and the message is not small talk / a past story.

**Data.** Same 88 stories, NOISY (primary) then SHARDED (secondary). Baselines a and a-turn = existing runs.

**Measures.** success; 27B tokens (all system2 calls, including b's note calls); mean wait per message, final
response time; tool use: tool calls, failed tool calls, off-goal writes, loop events. Secondary, asked by the
owner: 27B tokens in turns where a tool ran ("action turns") vs reply-only turns — always shown next to the total.

**Tests (NOISY; McNemar exact two-sided, paired by story).**
- **H9e-1** c-turn2 vs a: PASS if not worse (c-only ≥ a-only, or p ≥ 0.05) AND median 27B tokens < a AND
  median mean-wait ≤ a.
- **H9e-2** c-turn2 vs b-turn (a System 1 note instead of a 27B note): PASS if not worse AND median tokens < b.
- Secondary: b-turn vs a; c-turn2 vs a-turn; tool-use counts; scope counts; SHARDED versions.
No prompt or threshold changes after seeing results; a crashed run is re-run unchanged.

## v9f — c-turn3: System 1 says nothing it is unsure about (asked by the owner after v9e NOISY; locked 2026-11-21 before the run)

**Why (post-hoc, decided after reading v9e c-turn2 failures).** c-turn2 lost 9 stories that a got right; 3 of them
because System 1 wrote "request_human" into the note from the first message with confidence < 0.7 and the 27B
handed off. The owner asked: when System 1 is unsure, it should not write the goal.

**Bot c-turn3** = c-turn2 (same code, prompt, scope rule, goal rule) with one change: if the goal confidence
< tau_act (0.7) the note says "GOAL NOTE (System 1): unsure — work out the goal from the customer's messages"
(and the prompt is the full one, as before); if the message-kind confidence < 0.7 the kind line says "unsure".

**Data / measures.** Same 88 stories, NOISY (primary) then SHARDED. Baselines a, b-turn, c-turn2 = existing runs.

**Tests (NOISY, McNemar exact two-sided).** Same criteria as v9e:
- **H9f-1** c-turn3 vs a: not worse AND median tokens < a AND median mean-wait ≤ a.
- **H9f-2** c-turn3 vs b-turn: not worse AND median tokens < b.
- Secondary: c-turn3 vs c-turn2; number of messages where the goal was hidden.

**v9f correction (2026-11-21 00:40, before any c-turn3 result was used).** The threshold text above says 0.7, but the
code read `tau_act` from configs/thresholds.json, which on the A100 is **0.3** (Phase-3 MASSIVE calibration).
This also applies to v9e c-turn2 (its scope rule used 0.3, not 0.7 as written). The first c-turn3 run (58 NOISY
stories, kept as `cturn3_tau03`) therefore hid the goal on 0 messages. c-turn3 is re-run with a fixed
TAU_NOTE = 0.7 for "unsure" and for the full-prompt rule; criteria H9f-1 / H9f-2 unchanged.
