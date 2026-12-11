import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from src.ingestion.schemas import Document, DocumentMetadata
from src.ingestion.chunker import SemanticChunker
from src.retrieval.embedder import LocalSentenceTransformerEmbedder
from src.retrieval.vector_store import QdrantVectorStore

TXT_DIR = Path("data/extracted_text")
MANIFEST_PATH = Path("data/sample_docs/manifest.json")
EMBEDDING_DIM = 1024


def main():
    print("[1/4] โหลด embedding model...")
    embedder = LocalSentenceTransformerEmbedder()

    print("[2/4] เชื่อมต่อ Qdrant Cloud...")
    store = QdrantVectorStore()
    store.create_collection_if_not_exists(vector_size=EMBEDDING_DIM)

    print("[3/4] กำลังทำ Chunking + Embedding...")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    chunker = SemanticChunker()
    all_chunks = []

    for entry in manifest:
        pdf_name = entry["filename"]
        doc_id = Path(pdf_name).stem
        txt_path = TXT_DIR / f"{doc_id}.txt"

        if not txt_path.exists():
            print(f"  [skip] ไม่พบ {txt_path}")
            continue

        raw_text = txt_path.read_text(encoding="utf-8")
        metadata = DocumentMetadata(
            document_id=doc_id,
            title=entry.get("title", doc_id),
            source=pdf_name,
            publisher=entry.get("issuer"),
        )
        document = Document(metadata=metadata, raw_content=raw_text)
        chunks = chunker.chunk_document(document)

        embeddings = embedder.embed_documents([c.text for c in chunks])
        for chunk, emb in zip(chunks, embeddings):
            chunk.embedding = emb

        all_chunks.extend(chunks)
        print(f"  [ok] {txt_path.name} -> {len(chunks)} chunks")

    print("[4/4] อัปโหลดเวกเตอร์ขึ้น Qdrant Cloud...")
    store.upsert_chunks(all_chunks)
    print(f"สำเร็จ! อัปโหลดทั้งหมด {len(all_chunks)} chunks ขึ้น Qdrant Cloud")


if __name__ == "__main__":
    main()