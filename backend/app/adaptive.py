from __future__ import annotations

import re
from typing import Any
from .graph import EntityGraph
from .retrieval import Chunk, retrieve
from .vector import TfidfIndex
from .reranking import rerank


def classify_query(question: str) -> str:
    """Classify user query into specialized retrieval categories."""
    q_lower = question.lower().strip()

    if re.search(r"\b(define|definition|what is a|meaning of|what are)\b", q_lower):
        return "definition"
    if re.search(r"\b(figure|fig\.?|image|diagram|chart|plot|illustration|visual|architecture diagram)\b", q_lower):
        return "figure_visual"
    if re.search(r"\b(table|number|numeric|percent|percentage|how many|count|score|value|val)\b", q_lower):
        return "table_numeric"
    if re.search(r"\b(compare|difference|versus|vs|distinguish|similarities)\b", q_lower):
        return "comparison"
    if re.search(r"\b(relationship|connected|connection|between|link|impact|effect|relates)\b", q_lower):
        return "multi_hop"
    if re.search(r"\b(steps|procedure|method|methods|methodology|approach|how to|algorithm|workflow)\b", q_lower):
        return "procedure"
    if re.search(r"\b(summarize|summarise|summary|summarization|summarisation|overview|abstract|main purpose|main contribution|tl;?dr)\b", q_lower):
        return "summary"
    if re.search(r"\b(timeline|chronology|sequence|order|history|when)\b", q_lower):
        return "timeline"
    if re.search(r"\b(page|section|heading|where in|chapter)\b", q_lower):
        return "navigation"
    if re.search(r"\b(why|how does|explain|reason)\b", q_lower):
        return "why_how"

    return "fact_lookup"


def choose_mode(question: str) -> str:
    category = classify_query(question)
    if category in ("multi_hop", "comparison", "definition", "figure_visual"):
        return "graph"
    return "lexical"


def adaptive_retrieve(
    chunks: list[Chunk],
    graph: EntityGraph,
    vector_index: TfidfIndex,
    question: str,
    top_k: int,
    min_confidence: float = 0.0,
    document_ids: set[str] | None = None,
    embedding_index: Any | None = None,
) -> tuple[str, list[tuple[Chunk, float]]]:
    """Retrieve candidates across vector, graph, and lexical indexes with query classification."""
    query_category = classify_query(question)

    # For methodology/procedure questions, fetch more candidates to ensure comprehensive coverage
    effective_k = top_k * 2 if query_category in ("procedure", "figure_visual", "why_how", "summary") else top_k

    # 1. Fetch Graph Candidates
    graph_candidates = graph.retrieve(question, effective_k, min_confidence, document_ids)

    # 2. Fetch Vector TF-IDF Candidates
    vector_candidates = vector_index.retrieve(question, effective_k, document_ids)

    # 3. Fetch Dense Embedding Candidates if available
    embedding_candidates = []
    if embedding_index is not None:
        embedding_candidates = embedding_index.retrieve(question, effective_k, document_ids)

    # Merge candidates into unified pool
    merged: dict[str, tuple[Chunk, float]] = {}

    for chunk, score in graph_candidates:
        merged[chunk.chunk_id] = (chunk, score * 1.1)

    for chunk, score in vector_candidates:
        if chunk.chunk_id in merged:
            prev_chunk, prev_score = merged[chunk.chunk_id]
            merged[chunk.chunk_id] = (prev_chunk, max(prev_score, score) + 0.10)
        else:
            merged[chunk.chunk_id] = (chunk, score * 0.90)

    for chunk, score in embedding_candidates:
        if chunk.chunk_id in merged:
            prev_chunk, prev_score = merged[chunk.chunk_id]
            merged[chunk.chunk_id] = (prev_chunk, max(prev_score, score) + 0.15)
        else:
            merged[chunk.chunk_id] = (chunk, score)

    if query_category in ("procedure", "figure_visual"):
        fig_candidates = [
            c for c in chunks
            if (c.chunk_type == "figure" or c.image_path)
            and (not document_ids or c.document_id in document_ids)
        ]
        for fig_chunk in fig_candidates:
            fig_text_lower = fig_chunk.text.lower()
            if any(k in fig_text_lower for k in ("pipeline", "overview", "architecture", "method", "variant", "framework", "module", "figure 1", "figure 2")):
                merged[fig_chunk.chunk_id] = (fig_chunk, 0.90)
            elif query_category == "figure_visual":
                merged[fig_chunk.chunk_id] = (fig_chunk, 0.90)

    candidate_list = list(merged.values())

    if not candidate_list and chunks:
        # Only fall back to introductory chunks for broad summary/overview queries;
        # out-of-domain queries with zero matches should return empty to trigger refusal.
        q_lower = question.lower()
        is_overview = query_category == "summary" or any(
            kw in q_lower for kw in ("about", "document", "paper", "pdf", "topic", "main idea")
        )
        if is_overview:
            filtered = [c for c in chunks if not document_ids or c.document_id in document_ids]
            sorted_chunks = sorted(filtered, key=lambda c: (c.page, c.chunk_id))
            candidate_list = [(c, 0.5) for c in sorted_chunks[:top_k * 2]]

    # 4. Apply Reranking and Deduplication
    reranked = rerank(question, candidate_list, top_k)

    if graph_candidates and (embedding_candidates or vector_candidates):
        mode_name = "semantic_graph_hybrid_llm"
    elif graph_candidates:
        mode_name = "graph_only"
    else:
        mode_name = "adaptive_vector"

    return mode_name, reranked
