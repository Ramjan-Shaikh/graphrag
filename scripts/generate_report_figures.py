import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BENCH_FILE = ROOT / "data" / "evaluation" / "benchmark_results.json"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def make_architecture_diagram() -> Path:
    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    def draw_box(x, y, w, h, text, fill="#F8FAFC", lw=1.4, bold=False):
        rect = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.06,rounding_size=0.08",
            linewidth=lw, edgecolor="#0F172A", facecolor=fill
        )
        ax.add_patch(rect)
        ax.text(
            x + w / 2, y + h / 2, text,
            ha="center", va="center", fontsize=8.8,
            fontweight="bold" if bold else "normal",
            color="#0F172A", family="DejaVu Sans"
        )

    def draw_arrow(x1, y1, x2, y2):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="->", color="#0F172A", lw=1.3)
        )

    # Top: PDF Upload
    draw_box(3.2, 6.3, 3.6, 0.6, "Uploaded PDF Document\n(Research Papers, Manuals, Reports)", fill="#E2E8F0", bold=True)

    # Stage 1: Ingestion
    draw_box(0.8, 5.05, 3.8, 0.7, "Layout-Aware Text & OCR Parser\n(pypdf, Section Labels, <50 char OCR)", fill="#FFFFFF")
    draw_box(5.4, 5.05, 3.8, 0.7, "High-Res Vector Diagram Extractor\n(pypdfium2 300 DPI Crop + Captions)", fill="#FFFFFF")
    draw_arrow(4.4, 6.3, 2.7, 5.82)
    draw_arrow(5.6, 6.3, 7.3, 5.82)

    # Stage 2: Indexing
    draw_box(0.5, 3.65, 3.0, 0.8, "NetworkX Knowledge Graph\n12 Node/Edge Types\n15 Louvain Clusters", fill="#F1F5F9", bold=True)
    draw_box(3.8, 3.65, 2.4, 0.8, "TF-IDF Lexical Index\n(3,528+ Vocab Terms)", fill="#FFFFFF")
    draw_box(6.5, 3.65, 3.0, 0.8, "Dense Embedding Index\n& Visual Figure Store\n(/figures/)", fill="#FFFFFF")

    draw_arrow(2.7, 5.0, 2.0, 4.52)
    draw_arrow(2.7, 5.0, 5.0, 4.52)
    draw_arrow(7.3, 5.0, 8.0, 4.52)

    # Stage 3: Retrieval & Reranking
    draw_box(0.5, 2.35, 2.5, 0.7, "User Question\n& Query Classifier\n(11 Intent Types)", fill="#E2E8F0", bold=True)
    draw_box(3.5, 2.35, 3.0, 0.7, "Adaptive Hybrid Retrieval\n(Graph 1-2 Hop + Lexical + Visual)", fill="#FFFFFF")
    draw_box(7.0, 2.35, 2.5, 0.7, "Cross-Encoder Reranker\n& >=85% Dedup Filter", fill="#FFFFFF")

    draw_arrow(2.0, 3.6, 4.5, 3.12)
    draw_arrow(5.0, 3.6, 5.0, 3.12)
    draw_arrow(8.0, 3.6, 5.5, 3.12)
    draw_arrow(3.05, 2.7, 3.45, 2.7)
    draw_arrow(6.55, 2.7, 6.95, 2.7)

    # Stage 4: Synthesis & Verification
    draw_box(1.5, 1.1, 3.3, 0.75, "Grounded Synthesis Engine\nGemini 2.5 Flash (4.5s + 60s Breaker)\n+ Structured Offline Fallback", fill="#FFFFFF")
    draw_box(5.3, 1.1, 3.4, 0.75, "Hard Citation & Safety Guard\nPage Existence + [E1..Ek] Mapping\n+ Out-of-Domain Refusal", fill="#F1F5F9", bold=True)

    draw_arrow(8.25, 2.3, 4.85, 1.85)
    draw_arrow(4.85, 1.48, 5.25, 1.48)

    # Outputs
    draw_box(1.5, 0.1, 3.5, 0.6, "Verified Grounded Answer [E1..Ek]\n+ 300-DPI Diagram Lightbox", fill="#E2E8F0", bold=True)
    draw_box(5.5, 0.1, 3.2, 0.6, "Strict Refusal Policy\nINSUFFICIENT_EVIDENCE", fill="#FFFFFF")

    draw_arrow(6.2, 1.05, 3.5, 0.76)
    draw_arrow(7.3, 1.05, 7.1, 0.76)

    out_path = FIG_DIR / "system_architecture.png"
    plt.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path


def make_benchmark_charts() -> tuple[Path, Path]:
    data = json.loads(BENCH_FILE.read_text(encoding="utf-8"))
    methods = data["methods"]
    domains = data["domain_breakdown"]

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.edgecolor": "#0F172A",
        "axes.linewidth": 0.9,
    })

    # --- Figure 4.1: 6-Method Architectural Comparison (B&W / Grayscale + Hatching) ---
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

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.5), gridspec_kw={"width_ratios": [2.2, 1.0]})

    b1 = ax1.bar(x - 1.5 * width, hit_rates, width, label="Hit Rate (%)", color="#1E293B", edgecolor="black", hatch="")
    b2 = ax1.bar(x - 0.5 * width, precisions, width, label="Precision (%)", color="#94A3B8", edgecolor="black", hatch="//")
    b3 = ax1.bar(x + 0.5 * width, recalls, width, label="Recall (%)", color="#CBD5E1", edgecolor="black", hatch="..")
    b4 = ax1.bar(x + 1.5 * width, faithfulness, width, label="Faithfulness (%)", color="#FFFFFF", edgecolor="black", hatch="xx")

    ax1.set_title("6-Method Architectural Benchmark (105 Test Cases)", fontweight="bold", pad=10)
    ax1.set_ylabel("Score (%)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.5)
    ax1.set_ylim(0, 120)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#64748B")
    ax1.legend(loc="upper right", fontsize=8, ncol=2, frameon=True, edgecolor="black")

    for bars in (b1, b3):
        for bar in bars:
            h = bar.get_height()
            ax1.annotate(f"{h:.1f}", xy=(bar.get_x() + bar.get_width() / 2, h),
                         xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=7)

    colors_lat = ["#CBD5E1"] * 5 + ["#1E293B"]
    bars_lat = ax2.bar(x, latencies, width=0.55, color=colors_lat, edgecolor="black")
    ax2.set_title("Query Latency (ms/query)", fontweight="bold", pad=10)
    ax2.set_ylabel("Latency (ms)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8, rotation=20, ha="right")
    ax2.set_ylim(0, max(latencies) * 1.28)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#64748B")
    for bar in bars_lat:
        h = bar.get_height()
        ax2.annotate(f"{h:.2f}", xy=(bar.get_x() + bar.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=7.5)

    plt.tight_layout()
    fig1_path = FIG_DIR / "benchmark_comparison.png"
    plt.savefig(fig1_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # --- Figure 4.2: Multi-Domain Performance Breakdown (B&W / Grayscale + Hatching) ---
    dom_names = list(domains.keys())
    dom_labels = [f"{d}\n(n={domains[d]['total_questions']})" for d in dom_names]
    dom_hit = [domains[d]["hit_rate"] * 100 for d in dom_names]
    dom_rec = [domains[d]["recall"] * 100 for d in dom_names]
    dom_prec = [domains[d]["precision"] * 100 for d in dom_names]
    dom_faith = [domains[d]["faithfulness"] * 100 for d in dom_names]

    xd = np.arange(len(dom_names))
    wd = 0.2

    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    db1 = ax.bar(xd - 1.5 * wd, dom_hit, wd, label="Hit Rate (%)", color="#1E293B", edgecolor="black")
    db2 = ax.bar(xd - 0.5 * wd, dom_rec, wd, label="Recall (%)", color="#94A3B8", edgecolor="black", hatch="..")
    db3 = ax.bar(xd + 0.5 * wd, dom_prec, wd, label="Precision (%)", color="#CBD5E1", edgecolor="black", hatch="//")
    db4 = ax.bar(xd + 1.5 * wd, dom_faith, wd, label="Faithfulness (%)", color="#FFFFFF", edgecolor="black", hatch="xx")

    ax.set_title("Multi-Domain Evaluation Breakdown (105 Human-Verified Cases)", fontweight="bold", pad=10)
    ax.set_ylabel("Percentage (%)")
    ax.set_xticks(xd)
    ax.set_xticklabels(dom_labels, fontsize=9)
    ax.set_ylim(0, 120)
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#64748B")
    ax.legend(loc="upper right", fontsize=8.5, ncol=2, frameon=True, edgecolor="black")

    for bars in (db1, db2, db4):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}", xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=7.5)

    plt.tight_layout()
    fig2_path = FIG_DIR / "domain_breakdown.png"
    plt.savefig(fig2_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    return fig1_path, fig2_path


if __name__ == "__main__":
    arch = make_architecture_diagram()
    f1, f2 = make_benchmark_charts()
    print("Generated B&W figures:", arch, f1, f2)
