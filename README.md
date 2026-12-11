# Compliance RAG Assistant

> Enterprise Knowledge Assistant สำหรับค้นหาและตอบคำถามจากประกาศ/กฎเกณฑ์ของ ก.ล.ต.
> พร้อม citation ที่ตรวจสอบย้อนกลับได้เสมอ — สร้างขึ้นเพื่อจำลองปัญหาจริงที่ compliance
> officer ในสถาบันการเงินเจอ ไม่ใช่แค่ demo "chat with PDF" ทั่วไป

🔗 **Live Demo:** [thai-sec-compliance-rag-assistant.streamlit.app](https://thai-sec-compliance-rag-assistant.streamlit.app/)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://thai-sec-compliance-rag-assistant.streamlit.app/)

---

## ทำไมโปรเจกต์นี้ถึงต่างจาก RAG demo ทั่วไป

โปรเจกต์ "chat with your PDF" ส่วนใหญ่หยุดแค่ตอบคำถามได้ แต่ในบริบทงาน compliance/finance
การตอบผิดแบบมั่นใจ (hallucination) มีต้นทุนสูงกว่าการตอบว่า "ไม่พบข้อมูล" มาก โปรเจกต์นี้จึงเน้น 3 เรื่องที่
demo ทั่วไปมักข้าม:

- **Citation ที่ verify ได้จริง** — ทุกคำตอบ trace กลับไปยัง source document + เลขหน้า/ข้อที่แน่นอน
- **Evaluation framework** — วัด retrieval hit rate, citation correctness และ answer correctness แบบ automated ด้วย LLM-as-a-Judge ไม่ใช่ eyeball เอา
- **Cloud-deployed Web App** — ใช้งานผ่านหน้าเว็บ Streamlit Cloud ที่เชื่อมต่อกับ Qdrant Cloud จริง พร้อมโหมดค้นหาบริบทโดยไม่เสียเครดิต LLM

รายละเอียดการออกแบบและ trade-off แต่ละจุด: [`docs/architecture.md`](docs/architecture.md)

## Demo

ระบบรันครบ end-to-end และ deploy ขึ้น Streamlit Community Cloud เรียบร้อยแล้ว แบ่งออกเป็น 3 แท็บหลัก:

1. **🔍 ค้นหาบริบท** — ค้นหา chunk ที่เกี่ยวข้องจาก Qdrant Cloud พร้อมคะแนนความเหมือน (ไม่ใช้เครดิต API)
2. **💬 ถาม-ตอบ** — สรุปคำตอบภาษาไทยโดยอ้างอิงเฉพาะบริบทที่ดึงมาได้ พร้อมเลข citation `[1]`, `[2]` ท้ายประโยค
3. **📊 ผล Evaluation** — แสดงผลเปรียบเทียบ Baseline vs Tuned และเจาะดูข้อที่ยังไม่ผ่านพร้อมเหตุผลจาก Judge

**ตัวอย่าง output จริงจากระบบ:**

```text
Q: การดำรงเงินกองทุนของผู้ประกอบธุรกิจฉบับปัจจุบันคือฉบับไหน?

A: ประกาศที่ใช้บังคับในปัจจุบันคือ ประกาศคณะกรรมการกำกับหลักทรัพย์และตลาดหลักทรัพย์
   ที่ กธ. 30/2567 เรื่อง การดำรงเงินกองทุนของผู้ประกอบธุรกิจ (ฉบับที่ 4) [1]

   ประกาศฉบับที่ 4 นี้แก้ไขเพิ่มเติมประกาศแม่ กธ. 26/2563 ลงวันที่ 8 ตุลาคม 2563
   มีผลใช้บังคับตั้งแต่วันที่ 1 พฤศจิกายน 2567 [2]

   [1] sec_10426_amendment4 หน้า 1
   [2] sec_10426_amendment4 หน้า 5 (ข้อ 7)
```

> *หมายเหตุ: ตอนทดสอบด้วย ground truth set เจอว่าคำถามแรกที่เขียนไว้ตอนต้น (`q001`) เข้าใจผิดว่า
> "การดำรงเงินกองทุน" (กลุ่มประกาศ กธ.) กับ "การคำนวณและการรายงานการคำนวณเงินกองทุน" (กลุ่มประกาศ สธ.)
> เป็นเรื่องเดียวกัน — ทั้งที่จริงเป็นคนละกลุ่มประกาศ ระบบตอบถูกต้องตามคำถามจริง แต่ ground truth
> เขียนผิด จึงแก้ไข ground truth ให้ตรงกับความเป็นจริงแทน เป็นตัวอย่างที่ดีว่าทำไม evaluation
> framework ถึงสำคัญ — มันช่วยจับความเข้าใจผิดได้ แม้จะเป็นความเข้าใจผิดของคนเขียนเองก็ตาม*

## Architecture

```text
SEC Documents (.pdf / .txt)
        │
        ▼
Ingestion & Semantic Chunking ──▶ BAAI/bge-m3 (1024-dim) ──▶ Qdrant Cloud
                                                                 │
User Query ──▶ Streamlit UI ──▶ Vector Search (Top-K) ───────────┘
                                       │
                                       ▼
                        Claude Sonnet (Grounded Generation + Citation)
```

ดูรายละเอียดเต็มพร้อม design decisions: [`docs/architecture.md`](docs/architecture.md)

## Tech Stack

| ส่วน | เครื่องมือ |
| --- | --- |
| Frontend / Web UI | Streamlit (Deployed on Streamlit Community Cloud) |
| Vector DB | Qdrant Cloud |
| Embedding Model | `BAAI/bge-m3` (1024 dimensions, รองรับภาษาไทย/อังกฤษ) |
| LLM & Judge | Anthropic Claude (`claude-sonnet-4-6`) |
| Evaluation | Custom LLM-as-a-Judge Harness (`src/eval/run_eval.py`) |
| Data Validation | Pydantic |

## Quickstart (รันในเครื่อง)

```bash
# 1. Clone repo
git clone https://github.com/MasterTintin/compliance-rag-assistant.git
cd compliance-rag-assistant

# 2. สร้าง virtual environment และติดตั้ง dependencies
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt

# 3. ตั้งค่า environment variables
cp .env.example .env
# ใส่ QDRANT_URL, QDRANT_API_KEY และ ANTHROPIC_API_KEY ในไฟล์ .env

# 4. Ingest เอกสารขึ้น Qdrant Cloud
python ingest_to_cloud.py

# 5. เปิดหน้าเว็บ Streamlit
streamlit run app.py
```

## Project Structure

```text
├── app.py                   # Streamlit Web Application (3 tabs: Retrieval, QA, Evaluation)
├── ingest_to_cloud.py       # สคริปต์แปลงข้อความ, สร้าง embedding และอัปโหลดขึ้น Qdrant Cloud
├── src/
│   ├── ingestion/           # PDF parser, semantic chunker และ Pydantic schemas
│   ├── retrieval/           # BAAI/bge-m3 embedder และ Qdrant vector store wrapper
│   ├── generation/          # Grounded answer generator พร้อมกฎคุม citation และแก้สระลอยภาษาไทย
│   └── eval/                # Evaluation harness 30 ข้อ (run_eval.py)
├── data/
│   ├── extracted_text/      # ข้อความที่สกัดจากประกาศ ก.ล.ต.
│   ├── eval_set.json        # ชุดคำถามทดสอบ + ground truth 30 ข้อ
│   └── eval_results.json    # ผลลัพธ์การประเมินล่าสุด
├── docs/
│   └── architecture.md      # Design decisions & trade-offs
└── tests/                   # Unit tests
```

## Evaluation Results

เปรียบเทียบผลบนชุดข้อสอบ 30 ข้อ (`src/eval/run_eval.py`) ระหว่างรอบแรก (Baseline) กับรอบล่าสุดหลังปรับจูน `top_k=8` และปรับปรุง prompt:

| Metric | Baseline (`top_k=5`) | Tuned (`top_k=8`) |
| --- | --- | --- |
| Retrieval Hit Rate | 29/30 (96.7%) | **30/30 (100.0%)** |
| Citation Correctness | 27/28 (96.4%) | **28/28 (100.0%)** |
| Answer Correctness (Claude-as-Judge) | 16/30 (53.3%) | **25/30 (83.3%)** |

**Finding ที่น่าสนใจ:**

- การเพิ่ม `top_k` จาก 5 เป็น 8 และการปรับ system prompt ช่วยให้ **Retrieval Hit Rate และ Citation Correctness แตะ 100%** และดัน **Answer Correctness จาก 53.3% ขึ้นมาที่ 83.3%** (+30.0 percentage points)
- ข้อที่ยัง `FAIL` อีก 5 ข้อ (เช่น `q008`, `q015`, `q020`, `q023`, `q024`) ส่วนใหญ่เป็นคำถามที่ต้องรวมเงื่อนไขย่อยข้ามหลายมาตรา หรือข้อมูลท้ายประกาศ (เช่น ชื่อ/ตำแหน่งผู้ลงนาม และวันมีผลบังคับใช้เปรียบเทียบกับวันประกาศ) ซึ่งเป็นแนวทางปรับปรุงต่อในอนาคต (เช่น metadata filtering และ parent-document retrieval)

## Known Limitations & Future Work

- **Cross-clause synthesis (5/30 ข้อที่ยังพลาด):** คำถามที่ต้องรวมรายการเงื่อนไขย่อยหลายข้อหรือเปรียบเทียบวันที่ประกาศกับวันมีผลบังคับใช้ยังมีความคลาดเคลื่อนในบางจุด — วางแผนเพิ่ม Hybrid Search (BM25 + Dense) และ Reranker ในเวอร์ชันถัดไป
- **Thai PDF OCR Artifacts:** ประกาศ ก.ล.ต. บางฉบับมีสระลอย/สระอำแยกตัวจากการสกัด PDF ปัจจุบันแก้ด้วยการ normalize ในระดับ prompt แล้ว แต่อนาคตควรทำ rule-based Thai text cleaner ตั้งแต่ขั้นตอน ingestion
- **Authentication & Access Control:** ปัจจุบันเปิดเป็น public demo ยังไม่มีระบบสิทธิ์การเข้าถึงเอกสารตามตำแหน่งงาน (RBAC)

## License

MIT — ดูรายละเอียดใน [LICENSE](LICENSE)

---

*โปรเจกต์นี้ใช้เอกสารประกาศสาธารณะจากสำนักงาน ก.ล.ต. เพื่อการศึกษาและทดสอบระบบเท่านั้น
ไม่ใช่ผลิตภัณฑ์ทางการเงินหรือคำแนะนำทางกฎหมายที่ใช้งานจริง*