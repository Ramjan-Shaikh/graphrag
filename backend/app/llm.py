from __future__ import annotations

from typing import Any
from .gemini_llm import call_gemini_api
from .retrieval import Chunk


def generate_grounded_answer(
    question: str, evidence: list[tuple[Chunk, float]]
) -> tuple[str, list[int]] | None:
    """Call grounded LLM provider (Gemini or OpenAI format).
    
    Returns (formatted_answer_string, list_of_cited_evidence_indexes) or None.
    """
    res = call_gemini_api(question, evidence)
    if not res:
        return None

    if res.get("insufficient_evidence"):
        return "I could not find enough supported evidence in the uploaded documents to answer this question.", []

    citations = res.get("citations", [])
    if not citations:
        return None

    cited_indexes = [int(c[1:]) - 1 for c in citations if c[1:].isdigit()]
    cited_indexes = [idx for idx in cited_indexes if 0 <= idx < len(evidence)]

    if not cited_indexes:
        return None

    cited_pages = sorted({evidence[idx][0].page for idx in cited_indexes})
    citation_suffix = " " + " ".join(f"[page {p}]" for p in cited_pages)
    answer_text = res.get("answer", "").strip()

    return f"{answer_text}{citation_suffix}", cited_indexes
