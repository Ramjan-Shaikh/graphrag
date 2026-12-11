import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BENCH_FILE = ROOT / "data" / "evaluation" / "benchmark_results.json"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    data = json.loads(BENCH_FILE.read_text(encoding="utf-8"))
    methods = data["methods"]
    domains = data["domain_breakdown"]

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.edgecolor": "#334155",
        "axes.linewidth": 0.8,
    })

    # --- Figure 1: 6-Method Architectural Comparison ---
    labels = [
        "TF-IDF\nBaseline",
        "Vector\nOnly",
        "Graph\nOnly",
        "Hybrid\n(No Rerank)",
        "Hybrid +\nRerank",
        "Proposed\nGraphRAG",
    ]
    keys = [
        "1_tfidf_baseline",
        "2_vector_only",
        "3_graph_only",
        "4_hybrid_without_reranking",
        "5_hybrid_with_reranking",
        "6_hybrid_with_gemini_verification",
    ]

    hit_rates = [methods[k]["evidence_hit_rate"] * 100 for k in keys]
    precisions = [methods[k]["evidence_precision"] * 100 for k in keys]
    recalls = [methods[k]["evidence_recall"] * 100 for k in keys]
    faithfulness = [methods[k]["faithfulness"] * 100 for k in keys]
    latencies = [methods[k]["latency_ms_per_query"] for k in keys]

    x = np.arange(len(labels))
    width = 0.2

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.6), gridspec_kw={"width_ratios": [2.2, 1.0]})

    b1 = ax1.bar(x - 1.5 * width, hit_rates, width, label="Hit Rate (%)", color="#6366f1")
    b2 = ax1.bar(x - 0.5 * width, precisions, width, label="Precision (%)", color="#38bdf8")
    b3 = ax1.bar(x + 0.5 * width, recalls, width, label="Recall (%)", color="#10b981")
    b4 = ax1.bar(x + 1.5 * width, faithfulness, width, label="Faithfulness (%)", color="#f59e0b")

    ax1.set_title("6-Method Architectural Benchmark (105 Test Cases)", fontweight="bold", pad=10)
    ax1.set_ylabel("Score (%)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.5)
    ax1.set_ylim(0, 115)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="upper right", fontsize=8, ncol=2, frameon=True)

    for bars in (b1, b3):
        for bar in bars:
            h = bar.get_height()
            ax1.annotate(f"{h:.1f}", xy=(bar.get_x() + bar.get_width() / 2, h),
                         xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=7)

    colors_lat = ["#64748b"] * 5 + ["#6366f1"]
    bars_lat = ax2.bar(x, latencies, width=0.55, color=colors_lat)
    ax2.set_title("Query Latency (ms/query)", fontweight="bold", pad=10)
    ax2.set_ylabel("Latency (ms)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8, rotation=20, ha="right")
    ax2.set_ylim(0, max(latencies) * 1.25)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    for bar in bars_lat:
        h = bar.get_height()
        ax2.annotate(f"{h:.2f}", xy=(bar.get_x() + bar.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=7.5)

    plt.tight_layout()
    fig1_path = FIG_DIR / "benchmark_comparison.png"
    plt.savefig(fig1_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    # --- Figure 2: Multi-Domain Performance Breakdown ---
    dom_names = list(domains.keys())
    dom_labels = [f"{d}\n(n={domains[d]['total_questions']})" for d in dom_names]
    dom_hit = [domains[d]["hit_rate"] * 100 for d in dom_names]
    dom_rec = [domains[d]["recall"] * 100 for d in dom_names]
    dom_prec = [domains[d]["precision"] * 100 for d in dom_names]
    dom_faith = [domains[d]["faithfulness"] * 100 for d in dom_names]

    xd = np.arange(len(dom_names))
    wd = 0.2

    fig, ax = plt.subplots(figsize=(9.5, 4.5))
    db1 = ax.bar(xd - 1.5 * wd, dom_hit, wd, label="Hit Rate (%)", color="#6366f1")
    db2 = ax.bar(xd - 0.5 * wd, dom_rec, wd, label="Recall (%)", color="#10b981")
    db3 = ax.bar(xd + 0.5 * wd, dom_prec, wd, label="Precision (%)", color="#38bdf8")
    db4 = ax.bar(xd + 1.5 * wd, dom_faith, wd, label="Faithfulness (%)", color="#f59e0b")

    ax.set_title("Multi-Domain Evaluation Breakdown (105 Human-Verified Cases)", fontweight="bold", pad=10)
    ax.set_ylabel("Percentage (%)")
    ax.set_xticks(xd)
    ax.set_xticklabels(dom_labels, fontsize=9)
    ax.set_ylim(0, 115)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper right", fontsize=8.5, ncol=2, frameon=True)

    for bars in (db1, db2, db4):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}", xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=7.5)

    plt.tight_layout()
    fig2_path = FIG_DIR / "domain_breakdown.png"
    plt.savefig(fig2_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Generated: {fig1_path}")
    print(f"Generated: {fig2_path}")


if __name__ == "__main__":
    main()
