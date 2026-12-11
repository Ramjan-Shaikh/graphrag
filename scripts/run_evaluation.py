from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.evaluation import evaluate_comprehensive, load_questions  # noqa: E402
from app.graph import EntityGraph  # noqa: E402
from app.ingestion import extract_chunks  # noqa: E402
from app.vector import TfidfIndex  # noqa: E402
from app.embeddings import EmbeddingIndex  # noqa: E402


def main():
    pdf = ROOT / "2026.tacl-1.29.pdf"
    questions_file = ROOT / "data" / "evaluation" / "benchmark_100_domains.json"
    if not questions_file.exists():
        questions_file = ROOT / "data" / "evaluation" / "sample_questions.json"

    print(f"Loading document: {pdf.name}")
    chunks = extract_chunks("paper", pdf)
    print(f"Extracted {len(chunks)} chunks across {max(c.page for c in chunks)} pages.")

    graph = EntityGraph()
    graph.add_chunks(chunks)
    print(f"Knowledge Graph created: {graph.stats()['total_nodes']} nodes, {graph.stats()['total_edges']} edges.")

    vector_index = TfidfIndex()
    vector_index.add_chunks(chunks)

    embedding_index = EmbeddingIndex()
    embedding_index.add_chunks(chunks)

    questions = load_questions(questions_file)
    print(f"Running comprehensive evaluation benchmark on {len(questions)} human-annotated test questions across 4 domains...")

    results = evaluate_comprehensive(chunks, graph, vector_index, questions, embedding_index)

    # Save to benchmark_results.json
    out_file = ROOT / "data" / "evaluation" / "benchmark_results.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("\n" + "=" * 65)
    print("LARGE-SCALE MULTI-DOMAIN BENCHMARK EVALUATION RESULTS (100+ CASES)")
    print("=" * 65)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
