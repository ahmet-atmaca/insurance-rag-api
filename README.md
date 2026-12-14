# Insurance Mini-RAG API

Eine lokale REST-API für **Retrieval-Augmented Generation (RAG)**, die Fragen zu Versicherungsbedingungen (PDF-Dokumenten) beantwortet – vollständig lokal ohne Cloud-Abhängigkeit, inklusive exakter Quellen- und Seitenangaben sowie Latenzmessung.

## Features

* **Lokale LLM- & Embedding-Pipeline:** Nutzt [Ollama](https://ollama.com) für Embeddings (`nomic-embed-text`) und Antwortgenerierung (`llama3.2`) – volle Datenkontrolle (On-Premise).
* **PDF-Ingestion & Chunking:** Liest PDF-Dokumente aus dem Ordner `data/` ein, zerlegt sie mit Überlappung in Textabschnitte und speichert sie persistent in **ChromaDB**.
* **Typsichere REST-API:** Gebaut mit **FastAPI** und **Pydantic** inklusive automatischer Eingabevalidierung und interaktiver Swagger-Dokumentation (`/docs`).
* **Transparente Antworten:** Jede Antwort enthält die verwendeten Textstellen, den Dokumentnamen, die Seitenzahl und die gemessene Antwortzeit (`latency_seconds`).

## Architektur

```text
PDFs (data/) ──► pypdf + Chunking ──► Ollama Embeddings ──► ChromaDB
                                                               │
User-Frage ────► FastAPI (/ask) ────► Similarity Search ◄──────┘
                                           │
                                           ▼
                                  Ollama LLM (llama3.2) ──► JSON-Antwort + Quellen
```

## Tech-Stack

* **Backend & Validierung:** Python, FastAPI, Uvicorn, Pydantic
* **LLM & Embeddings:** Ollama (`llama3.2`, `nomic-embed-text`)
* **Vektordatenbank:** ChromaDB
* **Dokumentenverarbeitung:** pypdf

## Projektstruktur

```text
insurance-rag-api/
├── app/
│   ├── __init__.py
│   ├── main.py       # FastAPI-Endpoints (/health, /ingest, /ask)
│   ├── models.py     # Pydantic Request- und Response-Schemas
│   └── rag.py        # Chunking, Embeddings, ChromaDB & Ollama-Logik
├── data/             # Ablageort für Versicherungs-PDFs
├── requirements.txt
└── README.md
```

## Voraussetzungen & Installation

1. **Ollama installieren** und die benötigten Modelle herunterladen:
   ```bash
   ollama pull llama3.2
   ollama pull nomic-embed-text
   ```

2. **Repository klonen & virtuelle Umgebung erstellen:**
   ```bash
   git clone <DEINE-REPO-URL>
   cd insurance-rag-api
   python -m venv .venv
   ```

3. **Umgebung aktivieren und Pakete installieren:**
   ```bash
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1

   # macOS / Linux
   source .venv/bin/activate

   pip install -r requirements.txt
   ```

4. **PDF ablegen:** Mindestens eine PDF-Datei (z. B. Versicherungsbedingungen) im Ordner `data/` speichern.

## Nutzung

1. **API starten:**
   ```bash
   uvicorn app.main:app --reload
   ```

2. **Swagger UI öffnen:** Im Browser `http://127.0.0.1:8000/docs` aufrufen.

3. **Dokumente indexieren (`POST /ingest`):**
   Liest alle PDFs aus `data/` ein und speichert die Vektoren in `chroma_db/`.

4. **Frage stellen (`POST /ask`):**

   **Beispiel-Request:**
   ```json
   {
     "question": "Was ist bei einem Glasschaden gedeckt?",
     "top_k": 3
   }
   ```

   **Beispiel-Response:**
   ```json
   {
     "answer": "Laut den Versicherungsbedingungen sind ...",
     "sources": [
       {
         "document": "versicherungsbedingungen.pdf",
         "page": 12,
         "snippet": "Bei Glasbruch sind die Kosten für..."
       }
     ],
     "model": "llama3.2",
     "latency_seconds": 2.45
   }
   ```