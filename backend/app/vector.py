from __future__ import annotations

import math
from collections import Counter

from .retrieval import Chunk, normalize_tokens


class TfidfIndex:
    """Dependency-free vector retrieval baseline for reproducible local experiments."""

    def __init__(self) -> None:
        self.chunks: dict[str, Chunk] = {}
        self.term_counts: dict[str, Counter[str]] = {}
        self.document_frequency: Counter[str] = Counter()

    def add_chunks(self, chunks: list[Chunk]) -> None:
        for chunk in chunks:
            if chunk.chunk_id in self.chunks:
                continue
            counts = Counter(normalize_tokens(chunk.text))
            self.chunks[chunk.chunk_id] = chunk
            self.term_counts[chunk.chunk_id] = counts
            self.document_frequency.update(counts.keys())

    def _idf(self, term: str) -> float:
        total = max(len(self.chunks), 1)
        return math.log((total + 1) / (self.document_frequency.get(term, 0) + 1)) + 1.0

    def retrieve(
        self, question: str, top_k: int, document_ids: set[str] | None = None
    ) -> list[tuple[Chunk, float]]:
        query_counts = Counter(normalize_tokens(question))
        if not query_counts:
            return []

        query_weights = {term: count * self._idf(term) for term, count in query_counts.items()}
        query_norm = math.sqrt(sum(weight * weight for weight in query_weights.values()))
        scored: list[tuple[Chunk, float]] = []
        for chunk_id, chunk in self.chunks.items():
            if document_ids and chunk.document_id not in document_ids:
                continue
            counts = self.term_counts[chunk_id]
            dot = sum(query_weights[term] * counts.get(term, 0) * self._idf(term) for term in query_weights)
            if not dot:
                continue
            chunk_norm = math.sqrt(sum((count * self._idf(term)) ** 2 for term, count in counts.items()))
            score = dot / max(query_norm * chunk_norm, 1e-9)
            scored.append((chunk, score))
        return sorted(scored, key=lambda item: item[1], reverse=True)[:top_k]

    def stats(self) -> dict[str, int]:
        return {"chunks": len(self.chunks), "vocabulary": len(self.document_frequency)}
