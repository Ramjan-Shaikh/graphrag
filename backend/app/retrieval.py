from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Chunk:
    chunk_id: str
    document_id: str
    page: int
    text: str
    section_or_region: str = "body"
    chunk_type: str = "text"  # "text", "table", "figure_caption", "heading", "scanned_text"
    heading: str | None = None
    table_reference: str | None = None
    figure_reference: str | None = None
    bounding_box: list[float] | None = None
    extraction_confidence: float = 1.0
    image_path: str | None = None

    @property
    def page_number(self) -> int:
        return self.page


def normalize_tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{3,}", text.lower()))


def retrieve(chunks: list[Chunk], question: str, top_k: int) -> list[tuple[Chunk, float]]:
    query_tokens = normalize_tokens(question)
    if not query_tokens:
        return []

    scored: list[tuple[Chunk, float]] = []
    for chunk in chunks:
        chunk_tokens = normalize_tokens(chunk.text)
        if not chunk_tokens:
            continue
        overlap = len(query_tokens & chunk_tokens)
        score = overlap / len(query_tokens)
        if score > 0:
            scored.append((chunk, score))

    return sorted(scored, key=lambda item: item[1], reverse=True)[:top_k]
