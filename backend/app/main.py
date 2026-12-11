from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Any
from uuid import uuid4

def _load_env_file() -> None:
    for env_path in [Path(".env"), Path(__file__).resolve().parents[2] / ".env"]:
        if env_path.exists():
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        k, v = k.strip(), v.strip().strip("'\"")
                        if k:
                            os.environ[k] = v

_load_env_file()

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .ingestion import extract_chunks
from .adaptive import adaptive_retrieve, classify_query
from .answering import (
    answer_from_evidence,
    answer_definition,
    answer_numeric_from_chunks,
    answer_numeric_result,
    answer_keyword_from_evidence,
    extract_abstract,
    extract_named_section,
    summarize_chunks,
)
from .evidence import prepare_evidence, verify_answer_and_citations
from .gemini_llm import call_gemini_api
from .llm import generate_grounded_answer
from .reranking import rerank
from .embeddings import EmbeddingIndex
from .graph import EntityGraph
from .retrieval import Chunk
from .vector import TfidfIndex


class QueryRequest(BaseModel):
    question: str = Field(min_length=3)
    top_k: int = Field(default=5, ge=1, le=20)
    min_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    document_ids: list[str] | None = None


class Evidence(BaseModel):
    evidence_id: str
    chunk_id: str
    document_id: str
    page: int
    text: str
    score: float
    image_url: str | None = None


class QueryResponse(BaseModel):
    answer: str
    confidence: float
    retrieval_mode: str
    status: str
    evidences: List[Evidence]


@dataclass
class StoredDocument:
    document_id: str
    filename: str
    path: Path
    pages: int
    chunks: int


app = FastAPI(
    title="Improved Multimodal GraphRAG API",
    version="1.0.0",
    description="Research-level Multimodal GraphRAG system for long-document question answering.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = Path("data/raw")
DATA_DIR.mkdir(parents=True, exist_ok=True)
DOCS_META_FILE = Path("data/documents.json")
DOCUMENTS: dict[str, StoredDocument] = {}
CHUNKS: list[Chunk] = []
GRAPH = EntityGraph()
VECTOR_INDEX = TfidfIndex()
EMBEDDING_INDEX = EmbeddingIndex()

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
FIGURES_DIR = Path("data/figures")
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/figures", StaticFiles(directory=FIGURES_DIR), name="figures")

PAPER_FIGURES_DIR = Path(__file__).resolve().parents[2] / "docs" / "figures"
PAPER_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/paper-figures", StaticFiles(directory=PAPER_FIGURES_DIR), name="paper_figures")


def _save_documents_metadata() -> None:
    data = [
        {
            "document_id": doc.document_id,
            "filename": doc.filename,
            "path": str(doc.path.resolve()) if hasattr(doc.path, 'resolve') else str(doc.path),
            "pages": doc.pages,
            "chunks": doc.chunks,
        }
        for doc in DOCUMENTS.values()
    ]
    DOCS_META_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DOCS_META_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def _rebuild_indexes() -> None:
    """Rebuild knowledge graph, vector index, and embedding index from active document chunks."""
    global CHUNKS, GRAPH, VECTOR_INDEX, EMBEDDING_INDEX

    CHUNKS = [c for c in CHUNKS if c.document_id in DOCUMENTS]
    GRAPH = EntityGraph()
    VECTOR_INDEX = TfidfIndex()
    EMBEDDING_INDEX = EmbeddingIndex()

    if CHUNKS:
        GRAPH.add_chunks(CHUNKS)
        VECTOR_INDEX.add_chunks(CHUNKS)
        EMBEDDING_INDEX.add_chunks(CHUNKS)


def _load_persisted_documents() -> None:
    global DOCUMENTS, CHUNKS
    project_root = Path(__file__).resolve().parents[2]
    if DOCS_META_FILE.exists():
        try:
            with open(DOCS_META_FILE, "r", encoding="utf-8") as f:
                entries = json.load(f)
            for item in entries:
                doc_path = Path(item["path"])
                # Try multiple path resolutions
                if not doc_path.exists():
                    doc_path = project_root / item["path"]
                if not doc_path.exists():
                    doc_path = Path(item["path"]).resolve()
                if doc_path.exists():
                    doc_id = item["document_id"]
                    extracted = extract_chunks(doc_id, doc_path)
                    if extracted:
                        pages = max(c.page for c in extracted)
                        DOCUMENTS[doc_id] = StoredDocument(
                            doc_id, item["filename"], doc_path, pages, len(extracted)
                        )
                        CHUNKS.extend(extracted)
                else:
                    print(f"[persistence] Skipping missing file: {item['path']}")
            if CHUNKS:
                _rebuild_indexes()
                return
        except Exception as e:
            print(f"Error loading persisted documents: {e}")

    # Fallback: auto-load default paper if nothing is loaded
    for default_name in ["2026.tacl-1.29.pdf"]:
        default_pdf = Path(default_name)
        if not default_pdf.exists():
            default_pdf = project_root / default_name
        if not DOCUMENTS and default_pdf.exists():
            doc_id = "default-tacl-paper"
            extracted = extract_chunks(doc_id, default_pdf)
            if extracted:
                pages = max(c.page for c in extracted)
                DOCUMENTS[doc_id] = StoredDocument(
                    doc_id, default_pdf.name, default_pdf, pages, len(extracted)
                )
                CHUNKS.extend(extracted)
                _rebuild_indexes()
                _save_documents_metadata()

_load_persisted_documents()





@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/app/")


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "stage": "production_ready",
        "gemini_api_configured": bool(os.getenv("GOOGLE_API_KEY") or os.getenv("OPENAI_API_KEY")),
        "active_documents": len(DOCUMENTS),
        "total_chunks": len(CHUNKS),
    }


@app.get("/graph/stats")
def graph_stats() -> dict[str, Any]:
    return {
        **GRAPH.stats(),
        **{f"vector_{key}": value for key, value in VECTOR_INDEX.stats().items()},
        "embedding_enabled": EMBEDDING_INDEX.enabled,
    }


@app.get("/graph/communities")
def graph_communities() -> list[dict[str, Any]]:
    """Return hierarchical Louvain community clusters with top entities and chunk coverage."""
    return GRAPH.compute_communities()


@app.get("/evaluation/benchmark")
def get_benchmark_results() -> dict[str, Any]:
    """Return empirical 6-method benchmark comparison evaluation results."""
    bench_file = Path("data/evaluation/benchmark_results.json")
    if bench_file.exists():
        try:
            with open(bench_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    from .evaluation import evaluate, load_questions
    q_file = Path("data/evaluation/sample_questions.json")
    if q_file.exists():
        questions = load_questions(q_file)
        return evaluate(CHUNKS, GRAPH, VECTOR_INDEX, questions, EMBEDDING_INDEX)
    return {}


@app.get("/documents")
def list_documents() -> list[dict[str, object]]:
    return [
        {
            "document_id": document.document_id,
            "filename": document.filename,
            "pages": document.pages,
            "chunks": document.chunks,
        }
        for document in DOCUMENTS.values()
    ]


@app.post("/documents", status_code=201)
async def upload_document(file: UploadFile = File(...)) -> dict[str, str]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    document_id = str(uuid4())
    destination = DATA_DIR / f"{document_id}.pdf"
    destination.write_bytes(await file.read())
    extracted = extract_chunks(document_id, destination)
    if not extracted:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="No extractable text was found.")

    pages = max(chunk.page for chunk in extracted)
    DOCUMENTS[document_id] = StoredDocument(document_id, file.filename, destination, pages, len(extracted))
    CHUNKS.extend(extracted)
    GRAPH.add_chunks(extracted)
    VECTOR_INDEX.add_chunks(extracted)
    EMBEDDING_INDEX.add_chunks(extracted)
    _save_documents_metadata()

    return {
        "document_id": document_id,
        "filename": file.filename,
        "pages": str(pages),
        "chunks": str(len(extracted)),
        "status": "uploaded_and_indexed",
    }


@app.delete("/documents/{document_id}")
def delete_document(document_id: str) -> dict[str, str]:
    if document_id not in DOCUMENTS:
        raise HTTPException(status_code=404, detail="Document ID not found.")

    doc = DOCUMENTS.pop(document_id)
    if doc.path.exists():
        doc.path.unlink(missing_ok=True)

    _rebuild_indexes()
    _save_documents_metadata()

    return {
        "status": "deleted",
        "document_id": document_id,
        "filename": doc.filename,
    }


@app.delete("/documents")
def delete_all_documents() -> dict[str, str]:
    count = len(DOCUMENTS)
    for doc in list(DOCUMENTS.values()):
        if doc.path.exists():
            doc.path.unlink(missing_ok=True)

    DOCUMENTS.clear()
    _rebuild_indexes()
    _save_documents_metadata()

    return {
        "status": "all_deleted",
        "count": str(count),
    }


@app.post("/query", response_model=QueryResponse)
def query_documents(request: QueryRequest) -> QueryResponse:
    if not DOCUMENTS:
        raise HTTPException(status_code=400, detail="Upload at least one PDF before querying.")

    selected_ids = set(request.document_ids or [])
    if selected_ids and not selected_ids.issubset(DOCUMENTS):
        raise HTTPException(status_code=404, detail="One or more document IDs do not exist.")

    active_chunks = [chunk for chunk in CHUNKS if not selected_ids or chunk.document_id in selected_ids]

    if not active_chunks:
        return QueryResponse(
            answer="I could not find enough supported evidence in the uploaded documents to answer this question.",
            confidence=0.0,
            retrieval_mode="none",
            status="insufficient_evidence",
            evidences=[],
        )

    retrieval_mode, candidate_results = adaptive_retrieve(
        CHUNKS,
        GRAPH,
        VECTOR_INDEX,
        request.question,
        request.top_k * 3,
        request.min_confidence,
        selected_ids or None,
        EMBEDDING_INDEX,
    )

    if not candidate_results:
        return QueryResponse(
            answer="I could not find enough supported evidence in the uploaded documents to answer this question.",
            confidence=0.0,
            retrieval_mode=retrieval_mode,
            status="insufficient_evidence",
            evidences=[],
        )

    reranked_candidates = rerank(request.question, candidate_results, request.top_k)

    # Out-of-domain guard: for non-summary queries, ensure at least one meaningful
    # query keyword actually appears in the retrieved evidence before answering.
    query_category = classify_query(request.question)
    if query_category != "summary":
        stopwords = {
            "what", "when", "where", "which", "who", "whom", "whose", "why", "how",
            "that", "this", "these", "those", "with", "from", "about", "into", "onto",
            "explain", "describe", "tell", "give", "show", "does", "have", "has", "had",
            "been", "being", "were", "will", "would", "could", "should", "there", "their",
            "document", "paper", "pdf", "file", "text", "section", "page",
        }
        q_tokens = [
            tok for tok in re.findall(r"[a-z0-9]{4,}", request.question.lower())
            if tok not in stopwords
        ]
        if q_tokens:
            combined_ev_text = " ".join(c.text.lower() for c, _ in reranked_candidates)
            if not any(tok in combined_ev_text for tok in q_tokens):
                return QueryResponse(
                    answer="I could not find enough supported evidence in the uploaded documents to answer this question.",
                    confidence=0.0,
                    retrieval_mode=retrieval_mode,
                    status="insufficient_evidence",
                    evidences=[],
                )

    gemini_res = call_gemini_api(request.question, reranked_candidates)

    if gemini_res:
        if gemini_res.get("insufficient_evidence"):
            return QueryResponse(
                answer="I could not find enough supported evidence in the uploaded documents to answer this question.",
                confidence=0.0,
                retrieval_mode="semantic_graph_hybrid_llm",
                status="insufficient_evidence",
                evidences=[],
            )

        ans_text = gemini_res.get("answer", "")

        def _unpack_citations(m: re.Match) -> str:
            tags = re.findall(r"E\d+", m.group(0))
            return " ".join(f"[{t}]" for t in tags) if tags else m.group(0)

        # Unpack grouped citations: ['E1', 'E3', 'E4'] → [E1] [E3] [E4]
        ans_text = re.sub(
            r"\[\s*['\"]?E\d+['\"]?(?:\s*,\s*['\"]?E\d+['\"]?)*\s*\]",
            _unpack_citations,
            ans_text,
        )
        # Also catch stray patterns like (E1, E3) or {E1, E2}
        ans_text = re.sub(
            r"[({]\s*['\"]?E\d+['\"]?(?:\s*,\s*['\"]?E\d+['\"]?)*\s*[)}]",
            _unpack_citations,
            ans_text,
        )
        citations = gemini_res.get("citations", [])
        conf = gemini_res.get("confidence", 0.85)

        cited_indexes = [int(c[1:]) - 1 for c in citations if c[1:].isdigit()]
        cited_indexes = [i for i in cited_indexes if 0 <= i < len(reranked_candidates)]

        cited_pages = sorted({reranked_candidates[i][0].page for i in cited_indexes}) if cited_indexes else []
        page_citation_suffix = " " + " ".join(f"[page {p}]" for p in cited_pages) if cited_pages else ""

        full_answer = f"{ans_text}{page_citation_suffix}".strip()

        verified_ans, verified_evidence, final_conf, is_insufficient = verify_answer_and_citations(
            full_answer, reranked_candidates, cited_indexes
        )

        if not is_insufficient:
            evidences_output = [
                Evidence(
                    evidence_id=f"E{i+1}",
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    page=chunk.page,
                    text=chunk.text,
                    score=round(score, 4),
                    image_url=chunk.image_path,
                )
                for i, (chunk, score) in enumerate(reranked_candidates[:request.top_k])
            ]
            return QueryResponse(
                answer=verified_ans,
                confidence=final_conf,
                retrieval_mode="semantic_graph_hybrid_llm",
                status="answered",
                evidences=evidences_output,
            )

    deterministic_answer = answer_from_evidence(request.question, reranked_candidates)

    verified_ans, verified_evidence, final_conf, is_insufficient = verify_answer_and_citations(
        deterministic_answer, reranked_candidates
    )

    if is_insufficient:
        return QueryResponse(
            answer="I could not find enough supported evidence in the uploaded documents to answer this question.",
            confidence=0.0,
            retrieval_mode=retrieval_mode,
            status="insufficient_evidence",
            evidences=[],
        )

    evidences_output = [
        Evidence(
            evidence_id=f"E{i+1}",
            chunk_id=chunk.chunk_id,
            document_id=chunk.document_id,
            page=chunk.page,
            text=chunk.text,
            score=round(score, 4),
            image_url=chunk.image_path,
        )
        for i, (chunk, score) in enumerate(reranked_candidates[:request.top_k])
    ]

    return QueryResponse(
        answer=verified_ans,
        confidence=final_conf,
        retrieval_mode=retrieval_mode,
        status="answered",
        evidences=evidences_output,
    )
