from fastapi import FastAPI, HTTPException
from app.models import QuestionRequest, AnswerResponse
from app.rag import ingest_pdfs, answer_question

app = FastAPI(
    title="Insurance Mini-RAG API",
    description="Lokaler Dokumenten-Q&A-Service mit FastAPI, Pydantic, ChromaDB und Ollama.",
    version="1.0.0",
)

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/ingest")
def run_ingest():
    result = ingest_pdfs()
    if result["chunks_indexed"] == 0:
        raise HTTPException(status_code=400, detail="Keine PDFs im Ordner 'data/' gefunden.")
    return result

@app.post("/ask", response_model=AnswerResponse)
def ask_question(request: QuestionRequest):
    try:
        return answer_question(request.question, request.top_k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))