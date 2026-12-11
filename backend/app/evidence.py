from __future__ import annotations

import re
from .retrieval import Chunk, normalize_tokens


def verify_answer_and_citations(
    answer: str,
    raw_evidence: list[tuple[Chunk, float]],
    cited_indexes: list[int] | None = None,
) -> tuple[str, list[tuple[Chunk, float]], float, bool]:
    """Verify that returned answer is backed by valid, non-hallucinated evidence.
    
    Returns: (final_answer_text, verified_evidence_tuples, confidence_score, insufficient_evidence_flag)
    """
    if not raw_evidence or not answer:
        return (
            "I could not find enough supported evidence in the uploaded documents to answer this question.",
            [],
            0.0,
            True,
        )

    all_document_pages = {chunk.page for chunk, _ in raw_evidence}
    raw_cited_pages = [int(m) for m in re.findall(r"\[page\s+(\d+)\]", answer, re.IGNORECASE)]
    if raw_cited_pages and not any(p in all_document_pages for p in raw_cited_pages):
        return (
            "I could not find enough supported evidence in the uploaded documents to answer this question.",
            [],
            0.0,
            True,
        )

    # Clean any page citations in text that aren't in the retrieved candidate evidence
    def _clean_citation(match: re.Match) -> str:
        p = int(match.group(1))
        return match.group(0) if p in all_document_pages else ""

    answer = re.sub(r"\[page\s+(\d+)\]", _clean_citation, answer).strip()

    # Clean any evidence IDs in text that exceed the available candidates (e.g. [E5] when only 4 items exist)
    valid_e_ids = {f"E{i+1}" for i in range(len(raw_evidence))}
    def _clean_e_citation(match: re.Match) -> str:
        eid = match.group(1)
        return match.group(0) if eid in valid_e_ids else ""

    answer = re.sub(r"\[(E\d+)\]", _clean_e_citation, answer)
    answer = re.sub(r"\[\s*\]", "", answer)
    # Collapse horizontal spaces while strictly preserving newlines for markdown formatting
    answer = re.sub(r"[ \t]+", " ", answer)
    answer = re.sub(r"\n{3,}", "\n\n", answer).strip()

    cited_pages_in_text = [
        int(m) for m in re.findall(r"\[page\s+(\d+)\]", answer, re.IGNORECASE)
    ]

    # Filter evidence list to keep only cited or top relevant evidence
    verified_evidence: list[tuple[Chunk, float]] = []
    seen_chunk_ids: set[str] = set()

    if cited_indexes:
        for idx in cited_indexes:
            if 0 <= idx < len(raw_evidence):
                chunk, score = raw_evidence[idx]
                if chunk.chunk_id not in seen_chunk_ids:
                    verified_evidence.append((chunk, score))
                    seen_chunk_ids.add(chunk.chunk_id)

    if cited_pages_in_text and not verified_evidence:
        for chunk, score in raw_evidence:
            if chunk.page in cited_pages_in_text and chunk.chunk_id not in seen_chunk_ids:
                verified_evidence.append((chunk, score))
                seen_chunk_ids.add(chunk.chunk_id)

    if not verified_evidence:
        # Fallback to top evidence items if no explicit index passed
        verified_evidence = raw_evidence[:3]

    # Verify textual/semantic overlap between answer and evidence
    answer_tokens = normalize_tokens(answer)
    evidence_tokens = set().union(*(normalize_tokens(c.text) for c, _ in verified_evidence))

    overlap = len(answer_tokens & evidence_tokens) / max(len(answer_tokens), 1)

    if overlap < 0.05 and "could not find" not in answer.lower():
        # Rejected due to low support / hallucination risk
        return (
            "I could not find enough supported evidence in the uploaded documents to answer this question.",
            [],
            0.0,
            True,
        )

    multi_evidence_factor = min(0.18, len(verified_evidence) * 0.04)
    top_score = verified_evidence[0][1] if verified_evidence else 0.10
    grounded_confidence = (overlap * 0.65) + multi_evidence_factor + (min(top_score, 0.5) * 0.20) + 0.10
    confidence = round(min(0.98, max(0.40, grounded_confidence)), 2)

    return answer, verified_evidence, confidence, False


def prepare_evidence(
    results: list[tuple[Chunk, float]], answer: str, top_k: int
) -> list[tuple[Chunk, float]]:
    """Remove duplicate text from repeated uploads and keep cited pages visible first."""
    page_match = re.search(r"\[page\s+(\d+)\]", answer, re.IGNORECASE)
    cited_page = int(page_match.group(1)) if page_match else None
    unique: dict[str, tuple[Chunk, float]] = {}
    for chunk, score in results:
        key = " ".join(chunk.text.lower().split())
        existing = unique.get(key)
        if existing is None or score > existing[1]:
            unique[key] = (chunk, score)

    ordered = list(unique.values())
    ordered.sort(
        key=lambda item: (
            0 if cited_page is not None and item[0].page == cited_page else 1,
            -item[1],
        )
    )
    return ordered[:top_k]
