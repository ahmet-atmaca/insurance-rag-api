
# RAG-Logik
# PDFs in Chunks zerlegen
# Als Embeddings in ChromaDB speichern
# Bei Fragen die besten Stellen an das lokale LLM übergeben

import os
import time
from pathlib import Path
from typing import Sequence

import chromadb
import ollama
from pypdf import PdfReader

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
CHROMA_PATH = "./chroma_db"
DATA_DIR = Path("./data")

ollama_client = ollama.Client(host=OLLAMA_HOST)
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = chroma_client.get_or_create_collection(name="insurance_docs")

def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


def get_embedding(text: str) -> Sequence[float | int]:
    response = ollama_client.embed(model=EMBED_MODEL, input=text)
    return response.embeddings[0]


def ingest_pdfs() -> dict:
    pdf_files = list(DATA_DIR.glob("*.pdf"))
    if not pdf_files:
        return {"status": "no_pdfs_found", "chunks_indexed": 0}

    total_chunks = 0
    for pdf_path in pdf_files:
        reader = PdfReader(pdf_path)
        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            chunks = chunk_text(text)

            for idx, chunk in enumerate(chunks):
                chunk_id = f"{pdf_path.name}_p{page_num}_c{idx}"
                embedding = get_embedding(chunk)
                collection.upsert(
                    ids=[chunk_id],
                    embeddings=[embedding],
                    documents=[chunk],
                    metadatas={"document": pdf_path.name, "page": page_num},
                )
                total_chunks += 1

    return {"status": "success", "files_processed": len(pdf_files), "chunks_indexed": total_chunks}


def answer_question(question: str, top_k: int = 3) -> dict:
    start_time = time.perf_counter()

    # 1. Frage einbetten & ähnliche Chunks suchen
    q_embedding = get_embedding(question)
    results = collection.query(query_embeddings=[q_embedding], n_results=top_k)

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    # 2. Kontext für das LLM zusammenbauen
    context_parts = []
    sources = []
    for doc, meta in zip(documents, metadatas):
        context_parts.append(f"[Quelle: {meta['document']}, Seite {meta['page']}]\n{doc}")
        sources.append({
            "document": meta["document"],
            "page": meta["page"],
            "snippet": doc[:200] + "..." if len(doc) > 200 else doc,
        })

    context = "\n\n---\n\n".join(context_parts)

    # 3. Antwort mit lokalem LLM generieren
    prompt = (
        "Du bist ein präziser Assistent für Versicherungsbedingungen. "
        "Beantworte die Frage ausschließlich anhand des folgenden Kontexts auf Deutsch. "
        "Wenn die Information nicht im Kontext steht, sage das klar.\n\n"
        f"Kontext:\n{context}\n\n"
        f"Frage: {question}"
    )

    response = ollama_client.chat(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
    )

    latency = round(time.perf_counter() - start_time, 2)

    return {
        "answer": response.message.content,
        "sources": sources,
        "model": LLM_MODEL,
        "latency_seconds": latency,
    }