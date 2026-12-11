from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

import networkx as nx
from .retrieval import Chunk

ENTITY_PATTERN = re.compile(r"\b(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,3}|[A-Z]{2,})\b")
CONCEPT_PATTERN = re.compile(r"\b(graphrag|retrieval|embedding|vector|triples|benchmark|evaluation|methodology|dataset|algorithm|citation|confidence)\b", re.IGNORECASE)
CLAIM_PATTERN = re.compile(r"\b(demonstrate|show|prove|achieve|outperform|improve|find|conclude)\b", re.IGNORECASE)


def normalize_entity(value: str) -> str:
    return " ".join(value.split()).strip(".,:;()[]")


class EntityGraph:
    """Multimodal Knowledge Graph built with NetworkX containing structured Node and Edge types."""

    def __init__(self) -> None:
        self.nx_graph = nx.MultiDiGraph()
        self.entity_to_chunks: dict[str, set[str]] = defaultdict(set)
        self.entity_names: dict[str, str] = {}
        self.entity_confidence: dict[str, float] = {}
        self.chunk_by_id: dict[str, Chunk] = {}
        self.edge_weights: dict[tuple[str, str], int] = defaultdict(int)
        self.edge_confidence: dict[tuple[str, str], float] = {}
        self._cached_communities: list[dict[str, Any]] = []

    @staticmethod
    def _entity_confidence(entity: str) -> float:
        if entity.isupper() and len(entity) >= 3:
            return 0.90
        if " " in entity:
            return 0.78
        if entity[:1].isupper():
            return 0.65
        return 0.40

    def add_chunks(self, chunks: list[Chunk]) -> None:
        for index, chunk in enumerate(chunks):
            self.chunk_by_id[chunk.chunk_id] = chunk

            # 1. Add Document Node
            doc_node_id = f"doc:{chunk.document_id}"
            if not self.nx_graph.has_node(doc_node_id):
                self.nx_graph.add_node(
                    doc_node_id,
                    type="Document",
                    document_id=chunk.document_id,
                    confidence=1.0,
                )

            # 2. Add Page Node
            page_node_id = f"page:{chunk.document_id}:p{chunk.page}"
            if not self.nx_graph.has_node(page_node_id):
                self.nx_graph.add_node(
                    page_node_id,
                    type="Page",
                    document_id=chunk.document_id,
                    page=chunk.page,
                    confidence=1.0,
                )
                self.nx_graph.add_edge(doc_node_id, page_node_id, relation="CONTAINS", confidence=1.0)

            # 3. Add Chunk Node
            chunk_node_id = f"chunk:{chunk.chunk_id}"
            self.nx_graph.add_node(
                chunk_node_id,
                type="Chunk",
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                page=chunk.page,
                section=chunk.section_or_region,
                chunk_type=chunk.chunk_type,
                text=chunk.text[:100],
                confidence=chunk.extraction_confidence,
            )
            self.nx_graph.add_edge(page_node_id, chunk_node_id, relation="CONTAINS", confidence=chunk.extraction_confidence)

            # Add PRECEDES edge to previous chunk on same page/doc
            if index > 0 and chunks[index - 1].document_id == chunk.document_id:
                prev_chunk_node = f"chunk:{chunks[index - 1].chunk_id}"
                self.nx_graph.add_edge(prev_chunk_node, chunk_node_id, relation="PRECEDES", confidence=1.0)

            # 4. Add Section / Heading Node
            if chunk.heading:
                heading_node_id = f"heading:{chunk.document_id}:{chunk.heading.lower()}"
                if not self.nx_graph.has_node(heading_node_id):
                    self.nx_graph.add_node(heading_node_id, type="Heading", name=chunk.heading, document_id=chunk.document_id)
                self.nx_graph.add_edge(chunk_node_id, heading_node_id, relation="BELONGS_TO_SECTION", confidence=1.0)

            # 5. Add Table / Figure Nodes if applicable
            if chunk.table_reference:
                table_node_id = f"table:{chunk.chunk_id}"
                self.nx_graph.add_node(table_node_id, type="Table", reference=chunk.table_reference, page=chunk.page)
                self.nx_graph.add_edge(chunk_node_id, table_node_id, relation="CONTAINS", confidence=1.0)
            if chunk.chunk_type == "figure" or chunk.image_path:
                fig_node_id = f"fig:{chunk.chunk_id}"
                self.nx_graph.add_node(
                    fig_node_id,
                    type="Figure",
                    name=chunk.heading or chunk.figure_reference or f"Figure p{chunk.page}",
                    reference=chunk.figure_reference or "",
                    page=chunk.page,
                    image_url=chunk.image_path,
                    confidence=chunk.extraction_confidence,
                )
                self.nx_graph.add_edge(page_node_id, fig_node_id, relation="CONTAINS", confidence=1.0)
                self.nx_graph.add_edge(fig_node_id, chunk_node_id, relation="REPRESENTS", confidence=1.0)
            elif chunk.figure_reference:
                fig_node_id = f"fig:{chunk.chunk_id}"
                self.nx_graph.add_node(fig_node_id, type="Figure", reference=chunk.figure_reference, page=chunk.page)
                self.nx_graph.add_edge(chunk_node_id, fig_node_id, relation="CONTAINS", confidence=1.0)

            # 6. Extract & Link Entities and Concepts
            entities = sorted(
                {
                    normalized
                    for raw in ENTITY_PATTERN.findall(chunk.text)
                    if len((normalized := normalize_entity(raw))) >= 3
                }
            )

            for entity in entities:
                key = entity.lower()
                self.entity_names[key] = entity
                conf = self._entity_confidence(entity)
                self.entity_confidence[key] = max(self.entity_confidence.get(key, 0.0), conf)
                self.entity_to_chunks[key].add(chunk.chunk_id)

                entity_node_id = f"entity:{key}"
                if not self.nx_graph.has_node(entity_node_id):
                    self.nx_graph.add_node(entity_node_id, type="Entity", name=entity, confidence=conf)
                self.nx_graph.add_edge(chunk_node_id, entity_node_id, relation="MENTIONS", confidence=conf)

            # Link co-occurring entities
            for i, left in enumerate(entities):
                for right in entities[i + 1 :]:
                    pair = tuple(sorted((left.lower(), right.lower())))
                    self.edge_weights[pair] += 1
                    conf = (self.entity_confidence[pair[0]] + self.entity_confidence[pair[1]]) / 2
                    self.edge_confidence[pair] = max(self.edge_confidence.get(pair, 0.0), conf)
                    left_node = f"entity:{pair[0]}"
                    right_node = f"entity:{pair[1]}"
                    if self.nx_graph.has_node(left_node) and self.nx_graph.has_node(right_node):
                        self.nx_graph.add_edge(left_node, right_node, relation="APPEARS_WITH", confidence=conf)

            # 7. Extract & Link Concepts and Claims
            concepts = CONCEPT_PATTERN.findall(chunk.text)
            for concept in set(concepts):
                c_key = concept.lower()
                c_node_id = f"concept:{c_key}"
                if not self.nx_graph.has_node(c_node_id):
                    self.nx_graph.add_node(c_node_id, type="Concept", name=c_key, confidence=0.85)
                self.nx_graph.add_edge(chunk_node_id, c_node_id, relation="EXPLAINS", confidence=0.80)

            if CLAIM_PATTERN.search(chunk.text):
                claim_node_id = f"claim:{chunk.chunk_id}"
                self.nx_graph.add_node(claim_node_id, type="Claim", page=chunk.page, text=chunk.text[:80])
                self.nx_graph.add_edge(chunk_node_id, claim_node_id, relation="SUPPORTS", confidence=0.75)

    def retrieve(
        self,
        question: str,
        top_k: int,
        min_confidence: float = 0.0,
        document_ids: set[str] | None = None,
    ) -> list[tuple[Chunk, float]]:
        question_entities = {
            normalize_entity(raw).lower()
            for raw in ENTITY_PATTERN.findall(question)
        }
        question_concepts = {c.lower() for c in CONCEPT_PATTERN.findall(question)}
        all_targets = question_entities | question_concepts

        if not all_targets:
            return []

        candidate_ids: dict[str, float] = defaultdict(float)

        # Entity match scoring
        for entity in question_entities:
            if self.entity_confidence.get(entity, 0.0) < min_confidence:
                continue
            for chunk_id in self.entity_to_chunks.get(entity, set()):
                if document_ids and self.chunk_by_id[chunk_id].document_id not in document_ids:
                    continue
                candidate_ids[chunk_id] += self.entity_confidence.get(entity, 0.0)

        # Graph multi-hop traversal scoring via NetworkX neighbor edges
        for target in all_targets:
            target_node = f"entity:{target}" if target in question_entities else f"concept:{target}"
            if self.nx_graph.has_node(target_node):
                # 1-hop & 2-hop neighbors
                for neighbor in self.nx_graph.neighbors(target_node):
                    if neighbor.startswith("chunk:"):
                        cid = neighbor[6:]
                        if cid in self.chunk_by_id:
                            if not document_ids or self.chunk_by_id[cid].document_id in document_ids:
                                candidate_ids[cid] += 0.40

        results = [
            (self.chunk_by_id[chunk_id], score / max(1, len(all_targets)))
            for chunk_id, score in candidate_ids.items()
        ]
        return sorted(results, key=lambda item: item[1], reverse=True)[:top_k]

    def compute_communities(self, resolution: float = 1.0) -> list[dict[str, Any]]:
        """Compute hierarchical Louvain communities on entity co-occurrence graph."""
        if self._cached_communities:
            return self._cached_communities

        G_entity = nx.Graph()
        for (u, v), w in self.edge_weights.items():
            G_entity.add_edge(u, v, weight=w)

        if not G_entity.nodes:
            return []

        try:
            raw_communities = list(nx.community.louvain_communities(G_entity, weight="weight", resolution=resolution, seed=42))
        except Exception:
            return []

        raw_communities.sort(key=len, reverse=True)
        communities: list[dict[str, Any]] = []

        for idx, comm in enumerate(raw_communities, 1):
            if len(comm) < 3:
                continue

            # Identify hub entities by weighted node degree
            hub_entities = sorted(comm, key=lambda e: G_entity.degree(e, weight="weight"), reverse=True)[:6]
            readable_hubs = [self.entity_names.get(h, h.title()) for h in hub_entities]

            # Collect related source chunks
            related_chunk_ids: set[str] = set()
            for ent in comm:
                related_chunk_ids.update(self.entity_to_chunks.get(ent, set()))

            comm_title = ", ".join(readable_hubs[:3])
            comm_node_id = f"community:c{idx}"

            if not self.nx_graph.has_node(comm_node_id):
                self.nx_graph.add_node(
                    comm_node_id,
                    type="Community",
                    community_id=idx,
                    title=comm_title,
                    size=len(comm),
                    top_entities=readable_hubs,
                )

            for ent in hub_entities:
                ent_node = f"entity:{ent}"
                if self.nx_graph.has_node(ent_node):
                    self.nx_graph.add_edge(ent_node, comm_node_id, relation="BELONGS_TO_COMMUNITY", confidence=0.90)

            for cid in list(related_chunk_ids)[:8]:
                chunk_node = f"chunk:{cid}"
                if self.nx_graph.has_node(chunk_node):
                    self.nx_graph.add_edge(chunk_node, comm_node_id, relation="COVERS_COMMUNITY", confidence=0.85)

            communities.append({
                "community_id": idx,
                "title": f"Community {idx}: {comm_title}",
                "entity_count": len(comm),
                "top_entities": readable_hubs,
                "sample_chunks": list(related_chunk_ids)[:5],
            })

        self._cached_communities = communities
        return communities

    def stats(self) -> dict[str, Any]:
        node_type_counts: dict[str, int] = defaultdict(int)
        for _, data in self.nx_graph.nodes(data=True):
            node_type_counts[data.get("type", "Unknown")] += 1

        edge_type_counts: dict[str, int] = defaultdict(int)
        for _, _, data in self.nx_graph.edges(data=True):
            edge_type_counts[data.get("relation", "Unknown")] += 1

        communities = self.compute_communities()

        return {
            "entities": len(self.entity_names),
            "edges": len(self.edge_weights),
            "chunks": len(self.chunk_by_id),
            "communities": len(communities),
            "total_nodes": self.nx_graph.number_of_nodes(),
            "total_edges": self.nx_graph.number_of_edges(),
            "node_types": dict(node_type_counts),
            "edge_types": dict(edge_type_counts),
        }
