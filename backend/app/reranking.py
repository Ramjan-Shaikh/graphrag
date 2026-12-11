from __future__ import annotations

import re
from .retrieval import Chunk, normalize_tokens


def deduplicate_chunks(results: list[tuple[Chunk, float]], similarity_threshold: float = 0.85) -> list[tuple[Chunk, float]]:
    """Remove duplicate or near-duplicate evidence chunks."""
    unique_results: list[tuple[Chunk, float]] = []
    seen_texts: list[set[str]] = []

    for chunk, score in results:
        tokens = normalize_tokens(chunk.text)
        if not tokens:
            continue

        is_duplicate = False
        for seen in seen_texts:
            overlap = len(tokens & seen) / max(1, min(len(tokens), len(seen)))
            if overlap >= similarity_threshold:
                is_duplicate = True
                break

        if not is_duplicate:
            unique_results.append((chunk, score))
            seen_texts.append(tokens)

    return unique_results


def rerank(question: str, results: list[tuple[Chunk, float]], top_k: int) -> list[tuple[Chunk, float]]:
    """Apply second-pass relevance reranking and duplicate removal."""
    if not results:
        return []

    # 1. Deduplicate candidate chunks
    deduped = deduplicate_chunks(results)

    # 2. Rescore with lexical, exact phrase, and structure alignment bonuses
    query_tokens = normalize_tokens(question)
    lower_question = question.lower().strip()

    rescored: list[tuple[Chunk, float]] = []
    for chunk, base_score in deduped:
        chunk_tokens = normalize_tokens(chunk.text)
        overlap_ratio = len(query_tokens & chunk_tokens) / max(len(query_tokens), 1)

        phrase_bonus = 0.15 if lower_question in chunk.text.lower() else 0.0
        heading_bonus = 0.10 if chunk.heading and chunk.heading.lower() in lower_question else 0.0
        visual_bonus = 0.12 if (chunk.chunk_type == "figure" and any(k in chunk.text.lower() for k in ("pipeline", "overview", "variant", "architecture", "figure 1", "figure 2"))) else 0.0
        confidence_weight = chunk.extraction_confidence

        final_score = (base_score * 0.55 + overlap_ratio * 0.25 + phrase_bonus + heading_bonus + visual_bonus) * confidence_weight
        rescored.append((chunk, final_score))

    sorted_results = sorted(rescored, key=lambda item: item[1], reverse=True)
    return sorted_results[:top_k]
