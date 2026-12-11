# Improved Multimodal GraphRAG for Long-Document Question Answering

A research-level, practical system for answering questions from uploaded PDF documents (research papers, books, technical manuals, policy documents, reports, forms, and scanned PDFs) with strict evidence grounding and page citations.

---

## 🌟 Key Features

1. **Structure-Aware Document Ingestion & OCR**: Page-aware extraction with OCR fallback for scanned pages, preserving headings, tables, figures, captions, and dynamic semantic section labels (`introduction`, `methodology`, `procedure`, `results`, `definitions`, `requirements`, etc.).
2. **NetworkX Multimodal Knowledge Graph**: Represents `Document`, `Page`, `Chunk`, `Heading`, `Entity`, `Concept`, `Table`, `Figure`, `Claim` as nodes with typed relations (`CONTAINS`, `PRECEDES`, `BELONGS_TO_SECTION`, `MENTIONS`, `APPEARS_WITH`, `EXPLAINS`, `SUPPORTS`) retaining source page and confidence attributes.
3. **Hybrid Retrieval & Cross-Encoder Reranking**: Combines SentenceTransformer dense embeddings, TF-IDF lexical search, NetworkX multi-hop graph traversal, query classification, relevance reranking, and duplicate evidence filtering.
4. **Google Gemini API Integration**: Native support for Google AI Studio API (`GOOGLE_API_KEY`, `LLM_MODEL=gemini-2.5-flash`) with structured JSON prompting, strict evidence-only answers, and refusal (`INSUFFICIENT_EVIDENCE`) when unsupported.
5. **Answer & Citation Verification**: Rigorously verifies that every cited page exists, verifies content overlap between answer and evidence, and rejects hallucinated claims or invalid citations.
6. **Interactive Web UI**: Single-page modern dark-mode UI with drag-and-drop PDF upload, live document manager, top-k slider, answer box with confidence badges, deduplicated evidence cards, and real-time knowledge graph statistics.
7. **6-Method RAG Evaluation Suite**: 20-question benchmark dataset evaluating accuracy, precision, recall, citation correctness, faithfulness, hallucination rate, and query latency across 6 RAG baseline methods.

---

## 🏗️ Architecture Pipeline

```
PDF Upload
 └──> Layout & Text Extraction / OCR Fallback
       └──> Page-Aware Structure & Metadata Chunking
             ├──> NetworkX Multimodal Knowledge Graph
             ├──> SentenceTransformers Dense Vector Index
             └──> TF-IDF Lexical Index
                   └──> Query Classifier (Definition, Fact, Summary, Table, Procedure, etc.)
                         └──> Hybrid Vector + Graph Candidate Retrieval
                               └──> Cross-Encoder Relevance Reranking & Deduplication
                                     └──> Google Gemini API Answer Generation
                                           └──> Citation & Overlap Verification Engine
                                                 └──> Final Grounded Answer & Page Evidence Cards
```

---

## 🕸️ Knowledge Graph Schema

* **Node Taxonomy:** `Document`, `Page`, `Chunk`, `Heading`, `Entity`, `Concept`, `Table`, `Figure`, `Caption`, `Definition`, `Procedure`, `Claim`.
* **Edge Taxonomy:** `CONTAINS`, `PRECEDES`, `BELONGS_TO_SECTION`, `MENTIONS`, `RELATED_TO`, `DEFINES`, `SUPPORTS`, `CONTRADICTS`, `APPEARS_WITH`, `REFERENCES`, `EXPLAINS`, `PART_OF`.

---

## 🚀 Quick Setup & Execution

### 1. Environment Setup

```powershell
# Create & activate virtual environment
py -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install requirements
pip install -r requirements.txt
```

### 2. Configure Google Gemini API (Optional for LLM mode)

To enable grounded LLM answers using Google Gemini:

```powershell
$env:GOOGLE_API_KEY = "your_google_ai_studio_api_key"
$env:LLM_MODEL = "gemini-2.5-flash"
```

*Note: If no API key is provided, the backend seamlessly runs in deterministic offline evidence-extraction mode.*

### 3. Start the FastAPI Server & UI

```powershell
uvicorn app.main:app --reload --app-dir backend --port 8765
```

- Open the Interactive Web Application: `http://127.0.0.1:8765/app/`
- API Documentation (Swagger): `http://127.0.0.1:8765/docs`

---

## 📊 Running Unit Tests & Benchmarks

Run the unit test suite:

```powershell
python -m unittest discover -s tests -v
```

Run the reproducible 6 RAG baseline evaluation benchmark on 20 test questions:

```powershell
python scripts/run_evaluation.py
```

---

## 🔌 API Endpoints Summary

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/documents` | Upload and index a PDF file |
| `GET` | `/documents` | List uploaded documents with page/chunk counts |
| `POST` | `/query` | Execute grounded QA with top-k candidates & document filtering |
| `GET` | `/graph/stats` | View knowledge graph nodes, edges, and vector stats |
| `GET` | `/health` | Check system status and API configuration |
