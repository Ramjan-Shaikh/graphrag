from __future__ import annotations

import os
from .retrieval import Chunk


class EmbeddingIndex:
    """Semantic vector index using SentenceTransformers with robust fallbacks."""

    def __init__(self) -> None:
        self.enabled = os.getenv("ENABLE_EMBEDDINGS", "1") != "0"
        self.model = None
        self.items: list[tuple[Chunk, list[float]]] = []
        if self.enabled:
            try:
                from sentence_transformers import SentenceTransformer
                model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
                self.model = SentenceTransformer(model_name)
            except Exception:
                self.enabled = False

    def add_chunks(self, chunks: list[Chunk]) -> None:
        if not self.enabled or self.model is None:
            return
        try:
            texts = [chunk.text for chunk in chunks]
            vectors = self.model.encode(texts, normalize_embeddings=True)
            self.items.extend((chunk, vector.tolist()) for chunk, vector in zip(chunks, vectors))
        except Exception:
            self.enabled = False

    def retrieve(self, question: str, top_k: int, document_ids: set[str] | None = None) -> list[tuple[Chunk, float]]:
        if not self.enabled or self.model is None or not self.items:
            return []
        try:
            query = self.model.encode(question, normalize_embeddings=True).tolist()
            scored = []
            for chunk, vector in self.items:
                if document_ids and chunk.document_id not in document_ids:
                    continue
                score = float(sum(a * b for a, b in zip(query, vector)))
                if score > 0.05:
                    scored.append((chunk, score))
            return sorted(scored, key=lambda item: item[1], reverse=True)[:top_k]
        except Exception:
            return []
