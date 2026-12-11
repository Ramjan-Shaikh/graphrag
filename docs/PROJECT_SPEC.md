# Improved Multimodal GraphRAG for Long-Document Question Answering

## 1. System Specification & Overview

This system provides a research-grade, grounded Question Answering pipeline for complex long documents (research papers, books, technical manuals, policy documents, reports, forms, and scanned PDFs).

It integrates:
- Layout-aware PDF ingestion & PyMuPDF block parsing
- Scanned page OCR fallback detection
- NetworkX Multimodal Knowledge Graph (`Document`, `Page`, `Chunk`, `Heading`, `Entity`, `Concept`, `Table`, `Figure`, `Claim`)
- Dense semantic vector indexing (`sentence-transformers`) + TF-IDF lexical search
- Query classification & hybrid candidate retrieval
- Relevance reranking & duplicate evidence filtering
- Google Gemini API (`gemini-2.5-flash`) answer generation
- Citation verification engine enforcing evidence grounding and refusal (`INSUFFICIENT_EVIDENCE`)

---

## 2. Research Question & Evaluation Scope

**Does confidence-filtered graph evidence combined with dense semantic embeddings, cross-encoder reranking, and Gemini API citation verification preserve evidence precision and recall while eliminating hallucination on heterogeneous long documents?**

---

## 3. Methods Compared (6 RAG Variations)

| Method | Indexing Modality | Reranking | LLM Verification |
| --- | --- | --- | --- |
| **1. TF-IDF Baseline** | Term Frequency - Inverse Doc Frequency | None | None |
| **2. Vector-Only** | SentenceTransformers Dense Embeddings | Cosine similarity | None |
| **3. Graph-Only** | NetworkX Entity & Concept Graph Traversal | Confidence weighting | None |
| **4. Hybrid GraphRAG (No Rerank)** | Merged Graph + Vector + Lexical | Simple max score | None |
| **5. Hybrid GraphRAG + Rerank** | Merged Graph + Vector + Lexical | Cross-Encoder & Deduplication | None |
| **6. Hybrid GraphRAG + Gemini** | Merged Graph + Vector + Lexical | Cross-Encoder & Deduplication | Gemini API Grounding |

---

## 4. Evidence Verification & Refusal Policy

1. Every retrieved evidence chunk includes `document_id`, `chunk_id`, `page`, `chunk_type`, `text`, and `score`.
2. Every generated answer must explicitly cite supporting pages in `[page X]` format based on candidate evidence IDs (`E1`, `E2`, ...).
3. If an answer claims facts not present in candidate evidence or cites non-existent pages, the citation verification engine rejects the answer and sets status to `insufficient_evidence`.
4. When evidence is inadequate or question is out-of-domain, the system outputs:
   > *"I could not find enough supported evidence in the uploaded documents to answer this question."*

---

## 5. Verification Commands

```powershell
# Run full unit test suite
python -m unittest discover -s tests -v

# Run 20-question evaluation benchmark comparing 6 RAG methods
python scripts/run_evaluation.py
```
