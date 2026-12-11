import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.adaptive import adaptive_retrieve, choose_mode, classify_query  # noqa: E402
from app.embeddings import EmbeddingIndex  # noqa: E402
from app.evidence import prepare_evidence, verify_answer_and_citations  # noqa: E402
from app.gemini_llm import _extract_json  # noqa: E402
from app.graph import EntityGraph  # noqa: E402
from app.ingestion import extract_chunks  # noqa: E402
from app.reranking import deduplicate_chunks, rerank  # noqa: E402
from app.retrieval import Chunk, retrieve  # noqa: E402
from app.vector import TfidfIndex  # noqa: E402
from app.answering import answer_from_evidence, extract_abstract, extract_named_section, summarize_chunks  # noqa: E402


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pdf_path = ROOT / "2026.tacl-1.29.pdf"
        cls.chunks = extract_chunks("paper", cls.pdf_path)
        cls.graph = EntityGraph()
        cls.graph.add_chunks(cls.chunks)
        cls.vector = TfidfIndex()
        cls.vector.add_chunks(cls.chunks)
        cls.embeddings = EmbeddingIndex()
        cls.embeddings.add_chunks(cls.chunks)

    def test_pdf_is_chunked_with_metadata(self):
        self.assertGreater(len(self.chunks), 0)
        self.assertGreaterEqual(self.chunks[0].page, 1)
        self.assertIsNotNone(self.chunks[0].chunk_type)
        self.assertIsNotNone(self.chunks[0].extraction_confidence)

    def test_lexical_retrieval_returns_evidence(self):
        results = retrieve(self.chunks, "triple extraction", 3)
        self.assertGreater(len(results), 0)

    def test_query_classification_and_mode_selection(self):
        self.assertEqual(classify_query("Define GraphRAG"), "definition")
        self.assertEqual(classify_query("Compare vector RAG with GraphRAG"), "comparison")
        self.assertEqual(choose_mode("What is the relationship between entities?"), "graph")

    def test_adaptive_retrieval_returns_candidates(self):
        mode, results = adaptive_retrieve(
            self.chunks,
            self.graph,
            self.vector,
            "What is the relationship between GraphRAG and retrieval?",
            5,
            0.0,
            None,
            self.embeddings,
        )
        self.assertIn("hybrid", mode)
        self.assertGreater(len(results), 0)

    def test_graph_stats_and_nodes(self):
        stats = self.graph.stats()
        self.assertGreater(stats["entities"], 0)
        self.assertGreater(stats["total_nodes"], 0)
        self.assertGreater(stats["total_edges"], 0)

    def test_reranking_and_deduplication(self):
        duped_results = [(self.chunks[0], 0.9), (self.chunks[0], 0.8), (self.chunks[1], 0.5)]
        deduped = deduplicate_chunks(duped_results)
        self.assertEqual(len(deduped), 2)

        reranked = rerank("GraphRAG retrieval", duped_results, 2)
        self.assertLessEqual(len(reranked), 2)

    def test_citation_verification_validates_valid_answer(self):
        answer = "GraphRAG improves retrieval performance [page 1]"
        ans, ev, conf, insufficient = verify_answer_and_citations(answer, [(self.chunks[0], 0.9)])
        self.assertFalse(insufficient)
        self.assertGreater(conf, 0.0)

    def test_citation_verification_rejects_invalid_page(self):
        answer = "GraphRAG improves retrieval performance [page 99999]"
        ans, ev, conf, insufficient = verify_answer_and_citations(answer, [(self.chunks[0], 0.9)])
        self.assertTrue(insufficient)
        self.assertEqual(conf, 0.0)

    def test_insufficient_evidence_flag(self):
        ans, ev, conf, insufficient = verify_answer_and_citations("", [])
        self.assertTrue(insufficient)
        self.assertIn("could not find enough supported evidence", ans)

    def test_json_extractor_from_llm_response(self):
        sample = '```json\n{"answer": "GraphRAG retrieves evidence.", "citations": ["E1"]}\n```'
        parsed = _extract_json(sample)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["answer"], "GraphRAG retrieves evidence.")

    def test_summary_returns_cited_sentences(self):
        answer, evidence = summarize_chunks(self.chunks)
        self.assertIn("[page", answer)
        self.assertGreater(len(evidence), 0)

    def test_abstract_query_extracts_abstract_section(self):
        answer, evidence = extract_abstract(self.chunks)
        self.assertIn("[page", answer)
        self.assertEqual(len(evidence), 1)

    def test_evidence_deduplicates_and_prioritizes_cited_page(self):
        first = self.chunks[0]
        cited = next(chunk for chunk in self.chunks if chunk.page == min(8, max(c.page for c in self.chunks)))
        results = [(first, 0.9), (first, 0.8), (cited, 0.1)]
        prepared = prepare_evidence(results, f"Finding [page {cited.page}]", 3)
        self.assertEqual(prepared[0][0].page, cited.page)


if __name__ == "__main__":
    unittest.main()
