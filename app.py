import json
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))
load_dotenv()

from src.retrieval.embedder import LocalSentenceTransformerEmbedder
from src.retrieval.vector_store import QdrantVectorStore
from src.generation.generator import ComplianceAnswerGenerator

EVAL_RESULTS_PATH = ROOT_DIR / "data" / "eval_results.json"
MANIFEST_PATH = ROOT_DIR / "data" / "sample_docs" / "manifest.json"

st.set_page_config(
    page_title="Compliance RAG Assistant (SEC Thailand)",
    page_icon="⚖️",
    layout="wide",
)


@st.cache_resource
def load_retrieval_components():
    embedder = LocalSentenceTransformerEmbedder()
    store = QdrantVectorStore()
    return embedder, store


@st.cache_resource
def load_generator():
    return ComplianceAnswerGenerator()


def render_retrieved_chunks(chunks: list[dict]):
    for idx, item in enumerate(chunks, start=1):
        payload = item.get("payload", {})
        score = item.get("score")
        doc_id = payload.get("document_id", "unknown")
        page = payload.get("page_number", "-")
        section = payload.get("section_title") or "-"
        score_text = f" | score: `{score:.4f}`" if isinstance(score, (int, float)) else ""

        with st.expander(f"[{idx}] `{doc_id}` — หน้า {page} ({section}){score_text}", expanded=(idx <= 2)):
            st.markdown(payload.get("text", ""))


st.title("⚖️ Compliance RAG Assistant — กฎเกณฑ์ ก.ล.ต.")
st.caption("ระบบค้นหาและตอบคำถามด้าน Compliance พร้อม Citation อ้างอิงแหล่งที่มา และแดชบอร์ดผล Evaluation")

with st.sidebar:
    st.header("ตั้งค่าการค้นหา")
    top_k = st.slider("จำนวน Chunk ที่ดึงมา (TOP_K)", min_value=1, max_value=15, value=8)

    st.divider()
    st.subheader("เอกสารในระบบ")
    if MANIFEST_PATH.exists():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        for entry in manifest:
            status = "✅" if entry.get("downloaded") else "⚠️"
            st.write(f"{status} `{entry.get('filename', 'unknown')}`")
    else:
        st.info("ไม่พบไฟล์ manifest.json")

tab_retrieval, tab_qa, tab_eval = st.tabs([
    "🔍 ค้นหาบริบท (ไม่ใช้เครดิต API)",
    "💬 ถาม-ตอบพร้อม Citation",
    "📊 ผล Evaluation (83.3%)",
])

# --- Tab 1: ค้นหา Chunk จาก Qdrant โดยตรง (ฟรี ไม่เรียก LLM) ---
with tab_retrieval:
    st.subheader("ทดสอบดึงบริบทจาก Qdrant + BAAI/bge-m3")
    query_r = st.text_input(
        "พิมพ์คำถามหรือหัวข้อกฎเกณฑ์ที่ต้องการค้นหา",
        placeholder="เช่น กำหนดระยะเวลาการยื่นรายงานของวันทำการสุดท้ายของเดือน",
        key="retrieval_query",
    )
    if st.button("ค้นหา Chunk", type="primary", key="btn_retrieval"):
        if not query_r.strip():
            st.warning("กรุณาพิมพ์คำถามก่อนครับ")
        else:
            with st.spinner("กำลังสร้าง Embedding และค้นหาใน Qdrant..."):
                embedder, store = load_retrieval_components()
                q_vec = embedder.embed_text(query_r.strip())
                chunks = store.search_similar(q_vec, top_k=top_k)

            st.success(f"ดึงข้อมูลสำเร็จ {len(chunks)} chunks")
            render_retrieved_chunks(chunks)

# --- Tab 2: ถาม-ตอบแบบ Grounded Generation ---
with tab_qa:
    st.subheader("ถาม-ตอบกฎเกณฑ์แบบอ้างอิงแหล่งที่มา")
    st.info("โหมดนี้จะเรียก Anthropic Claude เพื่อสังเคราะห์คำตอบจากบริบทที่ดึงมา (ต้องมีเครดิต API คงเหลือ)")
    query_qa = st.text_input(
        "คำถามด้าน Compliance",
        placeholder="เช่น กธ. 30/2567 (ฉบับที่ 4) มีวันประกาศและวันมีผลบังคับใช้วันใด",
        key="qa_query",
    )
    if st.button("สร้างคำตอบ", type="primary", key="btn_qa"):
        if not query_qa.strip():
            st.warning("กรุณาพิมพ์คำถามก่อนครับ")
        else:
            try:
                with st.spinner("กำลังค้นหาบริบทและให้ Claude สร้างคำตอบ..."):
                    embedder, store = load_retrieval_components()
                    generator = load_generator()
                    q_vec = embedder.embed_text(query_qa.strip())
                    chunks = store.search_similar(q_vec, top_k=top_k)
                    result = generator.generate_answer(question=query_qa.strip(), retrieved_chunks=chunks)

                st.markdown("### คำตอบ")
                st.markdown(result["answer"])

                sources = result.get("sources", {})
                if sources:
                    st.markdown("### แหล่งอ้างอิง (Sources)")
                    for ref_num, src in sources.items():
                        st.write(
                            f"- **[{ref_num}]** `{src.get('document_id')}` "
                            f"| หน้า `{src.get('page_number')}` "
                            f"| หัวข้อ: `{src.get('section_title') or '-'}`"
                        )

                st.markdown("### บริบทต้นฉบับที่ใช้ตอบ")
                render_retrieved_chunks(chunks)

            except Exception as exc:
                st.error(f"เกิดข้อผิดพลาดระหว่างเรียก Generation API: {exc}")

# --- Tab 3: แสดงผล Benchmark จาก data/eval_results.json ---
with tab_eval:
    st.subheader("สรุปผล Evaluation ชุดข้อสอบ 30 ข้อ")

    col_before, col_after = st.columns(2)
    with col_before:
        st.metric("รอบแรก (Baseline: top_k=5, judge max_tokens=200)", "60.0%", "18/30 ข้อ")
    with col_after:
        st.metric("รอบล่าสุด (Tuned: top_k=8, judge max_tokens=600)", "83.3%", "+23.3% (25/30 ข้อ)")

    if EVAL_RESULTS_PATH.exists():
        eval_data = json.loads(EVAL_RESULTS_PATH.read_text(encoding="utf-8"))
        total = len(eval_data)
        ret_hits = sum(1 for r in eval_data if r.get("retrieval_hit"))
        cit_checks = [r for r in eval_data if r.get("citation_correct") is not None]
        cit_ok = sum(1 for r in cit_checks if r.get("citation_correct"))
        ans_ok = sum(1 for r in eval_data if r.get("answer_correct"))

        m1, m2, m3 = st.columns(3)
        m1.metric("Retrieval Hit Rate", f"{ret_hits}/{total} ({ret_hits / total * 100:.1f}%)" if total else "0/0")
        m2.metric("Citation Correctness", f"{cit_ok}/{len(cit_checks)} ({cit_ok / len(cit_checks) * 100:.1f}%)" if cit_checks else "0/0")
        m3.metric("Answer Correctness", f"{ans_ok}/{total} ({ans_ok / total * 100:.1f}%)" if total else "0/0")

        st.divider()
        only_failed = st.checkbox("แสดงเฉพาะข้อที่ยังไม่ผ่าน (FAIL 5 ข้อ)", value=True)
        filtered = [r for r in eval_data if not r.get("answer_correct")] if only_failed else eval_data

        for r in filtered:
            status_icon = "✅" if r.get("answer_correct") else "❌"
            with st.expander(f"{status_icon} {r.get('question_id')}: {r.get('question')}"):
                st.write("**เหตุผลจาก Judge:**", r.get("judge_reason", "-"))
                st.write("**คำตอบจากระบบ:**")
                st.write(r.get("answer", "-"))
                st.write("**คำตอบที่คาดหวัง:**")
                st.write(r.get("expected_answer") if r.get("expected_answer") is not None else "`null` (ควรปฏิเสธตอบ)")
    else:
        st.warning("ยังไม่พบไฟล์ data/eval_results.json")