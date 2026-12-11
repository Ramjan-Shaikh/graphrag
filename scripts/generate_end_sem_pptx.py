import json
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
BENCH_FILE = ROOT / "data" / "evaluation" / "benchmark_results.json"
FIG_DIR = ROOT / "docs" / "figures"
OUT_PPTX = ROOT / "End_Sem_Presentation_Improved_Multimodal_GraphRAG.pptx"

BG_DARK = RGBColor(15, 23, 42)        # Slate 900
CARD_BG = RGBColor(30, 41, 59)        # Slate 800
CARD_ALT = RGBColor(23, 33, 51)
TEXT_LIGHT = RGBColor(248, 250, 252)  # Slate 50
TEXT_MUTED = RGBColor(148, 163, 184)  # Slate 400
PRIMARY = RGBColor(99, 102, 241)      # Indigo 500
ACCENT = RGBColor(16, 185, 129)       # Emerald 500
WARNING = RGBColor(245, 158, 11)      # Amber 500
SKY = RGBColor(56, 189, 248)          # Sky 400
WHITE = RGBColor(255, 255, 255)


def set_bg(slide, color=BG_DARK):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title_text: str, category: str = "END-SEMESTER PROJECT REVIEW"):
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = PRIMARY
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.28), Inches(12.0), Inches(0.95))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.text = category.upper()
    p0.font.size = Pt(10.5)
    p0.font.bold = True
    p0.font.color.rgb = ACCENT

    p1 = tf.add_paragraph()
    p1.text = title_text
    p1.font.size = Pt(22)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_LIGHT


def add_footer(slide, page_num: int):
    tb = slide.shapes.add_textbox(Inches(0.65), Inches(7.05), Inches(12.0), Inches(0.32))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = f"Dept. of CSE (AI & ML), VIT Pune  |  TY EDI Group 4  |  Guide: Prof. Madhuri Barhate                                           Slide {page_num}/14"
    p.font.size = Pt(9.5)
    p.font.color.rgb = TEXT_MUTED


def add_kpi_box(slide, left, top, width, height, value: str, label: str, val_color=ACCENT):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = CARD_BG
    box.line.color.rgb = val_color

    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_top = Inches(0.12)
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.text = value
    p1.font.size = Pt(22)
    p1.font.bold = True
    p1.font.color.rgb = val_color

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.text = label.upper()
    p2.font.size = Pt(9.5)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_MUTED


def add_bullet_card(slide, left, top, width, height, title: str, items: list[tuple[str, str]], border_color=PRIMARY, title_color=ACCENT, body_size=12):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = border_color

    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.22)
    tf.margin_right = Inches(0.22)
    tf.margin_top = Inches(0.16)

    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = title_color
    p.space_after = Pt(8)

    for lead, desc in items:
        pb = tf.add_paragraph()
        pb.space_after = Pt(6)
        r1 = pb.add_run()
        r1.text = f"▸ {lead}: " if desc else f"▸ {lead}"
        r1.font.size = Pt(body_size)
        r1.font.bold = True
        r1.font.color.rgb = SKY if desc else TEXT_LIGHT

        if desc:
            r2 = pb.add_run()
            r2.text = desc
            r2.font.size = Pt(body_size)
            r2.font.color.rgb = TEXT_LIGHT
    return shape


def add_styled_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]], highlight_last: bool = False, font_size: float = 10.5):
    tbl_shape = slide.shapes.add_table(1 + len(rows), len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = tbl_shape.table

    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = PRIMARY
        for p in cell.text_frame.paragraphs:
            p.font.bold = True
            p.font.size = Pt(font_size)
            p.font.color.rgb = WHITE

    for i, row in enumerate(rows, start=1):
        is_hl = highlight_last and (i == len(rows))
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.text = val
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(39, 51, 74) if is_hl else (CARD_BG if i % 2 == 1 else CARD_ALT)
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(font_size - 0.5)
                p.font.bold = is_hl or (j == 0)
                p.font.color.rgb = ACCENT if is_hl else (SKY if j == 0 else TEXT_LIGHT)
    return tbl_shape


def main():
    bench = json.loads(BENCH_FILE.read_text(encoding="utf-8"))
    methods = bench["methods"]
    domains = bench["domain_breakdown"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ==================== SLIDE 1: TITLE ====================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    card1 = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.95), Inches(11.73), Inches(5.6))
    card1.fill.solid()
    card1.fill.fore_color.rgb = CARD_BG
    card1.line.color.rgb = PRIMARY
    tf = card1.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.5)
    tf.margin_right = Inches(0.5)
    tf.margin_top = Inches(0.4)

    p = tf.paragraphs[0]
    p.text = "END-SEMESTER PROJECT PRESENTATION  •  AY 2026–27"
    p.font.size = Pt(12.5)
    p.font.bold = True
    p.font.color.rgb = ACCENT
    p.space_after = Pt(10)

    p2 = tf.add_paragraph()
    p2.text = "Improved Multimodal GraphRAG for Long-Document Question Answering"
    p2.font.size = Pt(28)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_LIGHT
    p2.space_after = Pt(14)

    p3 = tf.add_paragraph()
    p3.text = "Dept. of CSE (AI & ML)  |  Vishwakarma Institute of Technology, Pune  |  TY EDI Group 4"
    p3.font.size = Pt(13)
    p3.font.bold = True
    p3.font.color.rgb = SKY
    p3.space_after = Pt(14)

    add_styled_table(
        s1, 1.3, 4.1, 10.7, 2.05,
        ["Role", "Name", "Roll No.", "Email ID"],
        [
            ["Project Guide", "Prof. Madhuri Barhate", "—", "madhuri.barhate@vit.edu"],
            ["Member 1", "Sarthak Bhat", "49", "sarthak.bhat24@vit.edu"],
            ["Member 2", "Sarvesh Aleagaonkar", "50", "sarvesh.aleagaonkar24@vit.edu"],
            ["Member 3", "Ramjan Shaikh", "56", "ramjan.shaikh24@vit.edu"],
            ["Member 4", "Aaryan Shelar", "62", "aaryan.shelar24@vit.edu"],
        ],
        font_size=10.5,
    )

    # ==================== SLIDE 2: INTRODUCTION ====================
    s2 = prs.slides.add_slide(blank)
    set_bg(s2)
    add_header(s2, "1. Introduction & Project Overview")

    # Top KPI Strip
    add_kpi_box(s2, 0.65, 1.35, 2.8, 1.05, "100%", "Faithfulness", ACCENT)
    add_kpi_box(s2, 3.72, 1.35, 2.8, 1.05, "0.0%", "Hallucination", SKY)
    add_kpi_box(s2, 6.80, 1.35, 2.8, 1.05, "15", "Louvain Clusters", PRIMARY)
    add_kpi_box(s2, 9.88, 1.35, 2.8, 1.05, "5.16 ms", "Avg Latency", WARNING)

    add_bullet_card(
        s2, 0.65, 2.65, 5.85, 4.15,
        "Domain Need",
        [
            ("Target Documents", "Research papers, medical trials, legal contracts, financial reports (20–200+ pages)"),
            ("Complex Layouts", "Multi-column text, section hierarchies, tables, vector diagrams"),
            ("Manual Bottleneck", "20–40 min manual verification per technical query"),
            ("Core Goal", "Instant answers with exact page & diagram provenance"),
        ],
        border_color=PRIMARY,
    )
    add_bullet_card(
        s2, 6.8, 2.65, 5.88, 4.15,
        "System Capabilities",
        [
            ("300-DPI Diagram Extraction", "pypdfium2 vector cropping + caption pairing"),
            ("Knowledge Graph", "12 node types & 12 edge types in NetworkX"),
            ("Louvain Modularity", "1,511 entities grouped into 15 clusters (<0.2 s)"),
            ("Deterministic Guard", "Page validation + [E1..Ek] mapping + refusal"),
        ],
        border_color=ACCENT,
    )
    add_footer(s2, 2)

    # ==================== SLIDE 3: PROBLEM STATEMENT ====================
    s3 = prs.slides.add_slide(blank)
    set_bg(s3)
    add_header(s3, "2. Problem Statement & Traditional RAG Failure Modes")

    add_styled_table(
        s3, 0.65, 1.4, 12.03, 3.9,
        ["#", "Failure Mode", "Cause in Standard RAG", "Impact on Long-Document QA"],
        [
            ["1", "Chunk Fragmentation", "Fixed 256–512 token windows", "Severs cross-page entity relations & context"],
            ["2", "Multimodal Blindness", "Flat text / raster-only parsers", "Misses LaTeX vector diagrams, boxes & labels"],
            ["3", "Hallucinated Citations", "Unconstrained LLM generation", "Invents fake facts & invalid pages ([page 99])"],
            ["4", "Multi-Hop Deficit", "Single-vector cosine similarity", "Fails on relational queries across chapters"],
        ],
        font_size=11.5,
    )
    add_bullet_card(
        s3, 0.65, 5.5, 12.03, 1.3,
        "Objective Formula",
        [
            ("Input -> Output", "f(Document D, Query q) -> (Grounded Answer A, Evidences [E1..Ek], Confidence c)"),
            ("Safety Rule", "Return INSUFFICIENT_EVIDENCE whenever D lacks verified support"),
        ],
        border_color=WARNING,
        title_color=WARNING,
        body_size=12,
    )
    add_footer(s3, 3)

    # ==================== SLIDE 4: PROPOSED SOLUTION ====================
    s4 = prs.slides.add_slide(blank)
    set_bg(s4)
    add_header(s4, "3. Proposed Solution & Key Innovations")

    # 4-Column Pipeline Cards
    stages = [
        ("STAGE 1", "Ingestion & Vision", [("Layout Chunking", "Page + heading metadata"), ("OCR Fallback", "<50 chars/page trigger"), ("300-DPI Crop", "pypdfium2 vector figures")], PRIMARY),
        ("STAGE 2", "Graph & Clusters", [("12-Type Graph", "1,714 nodes / 56K edges"), ("Entity Weights", "0.90 / 0.78 / 0.65 tiers"), ("Louvain (Q)", "15 clusters in <0.2 s")], SKY),
        ("STAGE 3", "Hybrid Retrieval", [("11 Query Intents", "Definition, figure, hop"), ("Hybrid Fusion", "Graph + TF-IDF + Dense"), ("Reranker", ">=85% dedup + boost")], ACCENT),
        ("STAGE 4", "Verified Output", [("Circuit Breaker", "4.5s timeout / 60s 429"), ("Offline Fallback", "<0.1s 3-section answer"), ("Refusal Guard", "0.02s out-of-domain block")], WARNING),
    ]
    for idx, (tag, title, bullets, col) in enumerate(stages):
        left = 0.65 + idx * 3.08
        add_bullet_card(s4, left, 1.45, 2.88, 5.25, f"{tag}: {title}", bullets, border_color=col, title_color=col, body_size=11.5)
    add_footer(s4, 4)

    # ==================== SLIDE 5: LITERATURE REVIEW & RESEARCH GAPS ====================
    s5 = prs.slides.add_slide(blank)
    set_bg(s5)
    add_header(s5, "4. Literature Review & Research Gap Matrix")
    add_styled_table(
        s5, 0.65, 1.38, 12.03, 4.15,
        ["Method / Paper", "Structure", "Diagrams", "Modularity", "Citation Guard", "Indexing Speed"],
        [
            ["Standard RAG (Lewis et al., 2020)", "None", "No", "No", "No", "Fast"],
            ["DPR (Karpukhin et al., 2020)", "None", "No", "No", "No", "Fast"],
            ["RAPTOR (Sarthi et al., 2024)", "Summary Tree", "No", "Agglomerative", "No", "Moderate"],
            ["Self-RAG (Asai et al., 2024)", "Flat + Tokens", "No", "No", "Probabilistic", "Slow (SFT)"],
            ["Microsoft GraphRAG (Edge et al., 2024)", "Entity Graph", "No", "Leiden", "No", "Slow (>5 min)"],
            ["Improved Multimodal GraphRAG (Ours)", "Layout + Graph", "Yes (300 DPI)", "Louvain (Q)", "100% Deterministic", "Fast (<15 s)"],
        ],
        highlight_last=True,
        font_size=10.5,
    )
    add_bullet_card(
        s5, 0.65, 5.7, 12.03, 1.15,
        "Core Research Gap Solved",
        [
            ("Unified CPU Pipeline", "Combines 300-DPI vector diagram grounding + Louvain clustering + deterministic page/refusal guard without costly LLM indexing"),
        ],
        border_color=ACCENT,
        body_size=11.5,
    )
    add_footer(s5, 5)

    # ==================== SLIDE 6: SYSTEM ARCHITECTURE ====================
    s6 = prs.slides.add_slide(blank)
    set_bg(s6)
    add_header(s6, "5. System Architecture")
    arch_img = FIG_DIR / "system_architecture.png"
    if arch_img.exists():
        bg_box = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(1.38), Inches(8.15), Inches(5.45))
        bg_box.fill.solid()
        bg_box.fill.fore_color.rgb = WHITE
        bg_box.line.color.rgb = PRIMARY
        s6.shapes.add_picture(str(arch_img), Inches(0.85), Inches(1.5), width=Inches(7.75))

    add_bullet_card(
        s6, 9.0, 1.38, 3.68, 5.45,
        "Data Flow Summary",
        [
            ("1. Parse", "pypdf + pypdfium2 300 DPI"),
            ("2. Index", "NetworkX + Louvain + TF-IDF"),
            ("3. Route", "11-intent classifier + 1–2 hop"),
            ("4. Rerank", ">=85% overlap deduplication"),
            ("5. Verify", "Page check + [E1..Ek] map"),
            ("6. Output", "Answer + Lightbox or Refusal"),
        ],
        border_color=ACCENT,
        body_size=11.5,
    )
    add_footer(s6, 6)

    # ==================== SLIDE 7: METHODOLOGY - VISION & GRAPH ====================
    s7 = prs.slides.add_slide(blank)
    set_bg(s7)
    add_header(s7, "6. Methodology: Vision Extraction & Knowledge Graph")
    add_styled_table(
        s7, 0.65, 1.4, 12.03, 3.65,
        ["Component", "Implementation Details", "Measured Output (29-Page TACL Paper)"],
        [
            ["Vector Diagram Crop", "pypdfium2 2.0x (300 DPI) + colon regex (Figure N:)", "18 legible figures in data/figures/"],
            ["OCR Fallback", "Triggered automatically when page < 50 chars", "Calibrated confidence: 0.65 – 0.85"],
            ["12 Node Types", "Document, Page, Chunk, Heading, Entity, Concept, Table, Figure, Caption, Definition, Procedure, Claim", "1,714 total graph nodes"],
            ["12 Edge Types", "CONTAINS, PRECEDES, MENTIONS, APPEARS_WITH, EXPLAINS, SUPPORTS, etc.", "56,211 total graph edges"],
            ["Louvain Clustering", "nx.community.louvain_communities on entity graph", "15 clusters across 1,511 entities (<0.2 s)"],
        ],
        font_size=10.5,
    )
    add_bullet_card(
        s7, 0.65, 5.25, 12.03, 1.55,
        "Key Engineering Fix",
        [
            ("Raster vs. Vector", "pypdf.images extracted only dot bitmaps; pypdfium2 renders full vector shapes, arrows & labels"),
            ("Cluster Filtering", "Pruned micro-clusters (<3 entities) and ranked hubs by weighted degree"),
        ],
        border_color=PRIMARY,
        body_size=11.5,
    )
    add_footer(s7, 7)

    # ==================== SLIDE 8: METHODOLOGY - RETRIEVAL & GUARD ====================
    s8 = prs.slides.add_slide(blank)
    set_bg(s8)
    add_header(s8, "7. Methodology: Hybrid Retrieval, Synthesis & Citation Guard")
    add_styled_table(
        s8, 0.65, 1.4, 12.03, 3.7,
        ["Pipeline Step", "Algorithm / Rule", "Purpose"],
        [
            ["Query Classifier", "11 intents (definition, figure_visual, multi_hop, summary, etc.)", "Routes query & expands pool (2x top_k)"],
            ["Hybrid Scoring", "S_hybrid = alpha*S_dense + beta*S_graph + gamma*S_lex", "Combines semantic, 1–2 hop graph & TF-IDF"],
            ["Visual Boost & Dedup", "0.90 boost on diagram chunks; >=85% overlap pruning", "Surfaces figures without duplicate text"],
            ["Circuit Breaker", "4.5 s Gemini timeout + 60 s HTTP 429 breaker + offline fallback", "Eliminates 40–90 s API stalls (<0.1 s fallback)"],
            ["Citation & Refusal Guard", "1-to-1 [E1..Ek] map + page check + keyword overlap guard", "Strips orphan tags; 0.02 s out-of-domain refusal"],
        ],
        font_size=10.5,
    )
    add_bullet_card(
        s8, 0.65, 5.3, 12.03, 1.5,
        "Structured Offline Synthesis",
        [
            ("3-Section Format", "## Executive Summary  |  ## Key Methodological Details  |  ## Experimental Grounding"),
            ("Visual Payload", "Images attached to Gemini only on visual queries (<3 MB) for instant text responses"),
        ],
        border_color=ACCENT,
        body_size=11.5,
    )
    add_footer(s8, 8)

    # ==================== SLIDE 9: TECH STACK ====================
    s9 = prs.slides.add_slide(blank)
    set_bg(s9)
    add_header(s9, "8. Technology Stack")
    add_styled_table(
        s9, 0.65, 1.4, 12.03, 5.3,
        ["Layer", "Technologies & Versions", "Key Responsibility"],
        [
            ["Backend & REST API", "Python 3.13, FastAPI, Uvicorn, Pydantic", "8 REST endpoints, validation & persistent JSON store"],
            ["Knowledge Graph", "NetworkX 3.6.1 (MultiDiGraph + Louvain)", "12-type graph indexing, 1–2 hop traversal & 15 clusters"],
            ["PDF & Computer Vision", "pypdf, pypdfium2 5.15.1 (300 DPI)", "Layout chunking, OCR trigger & vector diagram cropping"],
            ["Retrieval & Reranking", "scikit-learn (TF-IDF), NumPy", "Lexical scoring, >=85% deduplication & overlap checks"],
            ["LLM & Fallback", "Google Gemini 2.5 Flash + Local Engine", "JSON-grounded QA with 4.5s/60s circuit breaker"],
            ["Frontend Dashboard", "HTML5, CSS3, Vanilla JS", "Separated QA & 105-Benchmark workspaces + Lightbox"],
            ["Testing & Reporting", "unittest, Matplotlib, python-docx/pptx", "13 unit tests, 105-case benchmark & IEEE/PPT export"],
        ],
        font_size=11,
    )
    add_footer(s9, 9)

    # ==================== SLIDE 10: TESTING & VERIFICATION ====================
    s10 = prs.slides.add_slide(blank)
    set_bg(s10)
    add_header(s10, "9. Testing, Safety Checks & Verification")
    add_styled_table(
        s10, 0.65, 1.4, 12.03, 4.15,
        ["Test / Check", "Expected Result", "Observed Result", "Status"],
        [
            ["Unit Test Suite (13 Tests)", "All 13 pipeline modules pass", "13/13 passed in 12.36 s", "PASS"],
            ["Louvain Clustering", "Group 1,511 entities into clusters", "15 clusters in < 0.2 s", "PASS"],
            ["Diagram Serving (/figures/)", "Serve 300-DPI cropped figures", "HTTP 200 (241,938 bytes)", "PASS"],
            ["Orphan Citation Guard", "1-to-1 [E1..Ek] evidence mapping", "Orphan [E5] tags stripped", "PASS"],
            ["Out-of-Domain Refusal", "Refuse unrelated query", "INSUFFICIENT_EVIDENCE (0.02 s)", "PASS"],
            ["HTTP 429 Circuit Breaker", "Fast fallback on API throttling", "< 0.1 s structured synthesis", "PASS"],
        ],
        font_size=10.5,
    )
    add_kpi_box(s10, 0.65, 5.75, 2.8, 1.05, "0.45 GB", "RAM Usage", SKY)
    add_kpi_box(s10, 3.72, 5.75, 2.8, 1.05, "0.25 GB", "Disk Storage", PRIMARY)
    add_kpi_box(s10, 6.80, 5.75, 2.8, 1.05, "0% GPU", "CPU-Only Run", ACCENT)
    add_kpi_box(s10, 9.88, 5.75, 2.8, 1.05, "Rs. 0", "Total Cost", WARNING)
    add_footer(s10, 10)

    # ==================== SLIDE 11: 6-METHOD BENCHMARK RESULTS ====================
    s11 = prs.slides.add_slide(blank)
    set_bg(s11)
    add_header(s11, "10. Benchmark Results: 6-Method Comparison (105 Cases)")
    m_rows = [
        ["1. TF-IDF Baseline", f"{methods['1_tfidf_baseline']['evidence_hit_rate']*100:.1f}%", f"{methods['1_tfidf_baseline']['evidence_precision']:.4f}", f"{methods['1_tfidf_baseline']['evidence_recall']:.4f}", f"{methods['1_tfidf_baseline']['faithfulness']*100:.0f}%", f"{methods['1_tfidf_baseline']['latency_ms_per_query']:.2f} ms"],
        ["2. Vector-Only", f"{methods['2_vector_only']['evidence_hit_rate']*100:.1f}%", f"{methods['2_vector_only']['evidence_precision']:.4f}", f"{methods['2_vector_only']['evidence_recall']:.4f}", f"{methods['2_vector_only']['faithfulness']*100:.0f}%", f"{methods['2_vector_only']['latency_ms_per_query']:.2f} ms"],
        ["3. Graph-Only", f"{methods['3_graph_only']['evidence_hit_rate']*100:.1f}%", f"{methods['3_graph_only']['evidence_precision']:.4f}", f"{methods['3_graph_only']['evidence_recall']:.4f}", f"{methods['3_graph_only']['faithfulness']*100:.1f}%", f"{methods['3_graph_only']['latency_ms_per_query']:.2f} ms"],
        ["4. Hybrid (No Rerank)", f"{methods['4_hybrid_without_reranking']['evidence_hit_rate']*100:.1f}%", f"{methods['4_hybrid_without_reranking']['evidence_precision']:.4f}", f"{methods['4_hybrid_without_reranking']['evidence_recall']:.4f}", f"{methods['4_hybrid_without_reranking']['faithfulness']*100:.0f}%", f"{methods['4_hybrid_without_reranking']['latency_ms_per_query']:.2f} ms"],
        ["5. Hybrid + Rerank", f"{methods['5_hybrid_with_reranking']['evidence_hit_rate']*100:.1f}%", f"{methods['5_hybrid_with_reranking']['evidence_precision']:.4f}", f"{methods['5_hybrid_with_reranking']['evidence_recall']:.4f}", f"{methods['5_hybrid_with_reranking']['faithfulness']*100:.0f}%", f"{methods['5_hybrid_with_reranking']['latency_ms_per_query']:.2f} ms"],
        ["6. Proposed GraphRAG", f"{methods['6_hybrid_with_gemini_verification']['evidence_hit_rate']*100:.1f}%", f"{methods['6_hybrid_with_gemini_verification']['evidence_precision']:.4f}", f"{methods['6_hybrid_with_gemini_verification']['evidence_recall']:.4f}", f"{methods['6_hybrid_with_gemini_verification']['faithfulness']*100:.0f}%", f"{methods['6_hybrid_with_gemini_verification']['latency_ms_per_query']:.2f} ms"],
    ]
    add_styled_table(
        s11, 0.65, 1.4, 5.65, 5.3,
        ["Method", "Hit", "Prec.", "Recall", "Faith.", "Latency"],
        m_rows,
        highlight_last=True,
        font_size=9.5,
    )
    bench_img = FIG_DIR / "benchmark_comparison.png"
    if bench_img.exists():
        bg_box = s11.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.5), Inches(1.4), Inches(6.18), Inches(5.3))
        bg_box.fill.solid()
        bg_box.fill.fore_color.rgb = WHITE
        bg_box.line.color.rgb = PRIMARY
        s11.shapes.add_picture(str(bench_img), Inches(6.6), Inches(2.45), width=Inches(5.98))
    add_footer(s11, 11)

    # ==================== SLIDE 12: MULTI-DOMAIN RESULTS ====================
    s12 = prs.slides.add_slide(blank)
    set_bg(s12)
    add_header(s12, "11. Multi-Domain Evaluation Breakdown (4 Domains)")
    d_rows = [
        [dname, str(ds["total_questions"]), f"{ds['hit_rate']*100:.1f}%", f"{ds['precision']:.4f}", f"{ds['recall']:.4f}", f"{ds['faithfulness']*100:.0f}%", f"{ds['latency_ms']:.2f} ms"]
        for dname, ds in domains.items()
    ]
    add_styled_table(
        s12, 0.65, 1.4, 6.2, 3.2,
        ["Domain", "n", "Hit", "Prec.", "Recall", "Faith.", "Latency"],
        d_rows,
        font_size=9.5,
    )
    add_bullet_card(
        s12, 0.65, 4.8, 6.2, 1.95,
        "Key Highlights",
        [
            ("Medical & Biomedical", "93.3% Hit Rate | 0.6667 Recall"),
            ("AI & CS Research", "80.0% Hit Rate | 0.4294 Recall"),
            ("Zero Hallucination", "100% Faithfulness across all 105 cases"),
        ],
        border_color=ACCENT,
        body_size=11.5,
    )
    dom_img = FIG_DIR / "domain_breakdown.png"
    if dom_img.exists():
        bg_box = s12.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.05), Inches(1.4), Inches(5.63), Inches(5.35))
        bg_box.fill.solid()
        bg_box.fill.fore_color.rgb = WHITE
        bg_box.line.color.rgb = ACCENT
        s12.shapes.add_picture(str(dom_img), Inches(7.15), Inches(2.25), width=Inches(5.43))
    add_footer(s12, 12)

    # ==================== SLIDE 13: LIMITATIONS & FUTURE SCOPE ====================
    s13 = prs.slides.add_slide(blank)
    set_bg(s13)
    add_header(s13, "12. Limitations & Future Scope")
    add_bullet_card(
        s13, 0.65, 1.45, 5.85, 5.25,
        "Current Limitations",
        [
            ("Domain PDF Dependency", "Legal (16%) & Financial (40%) need domain PDFs uploaded for peak recall"),
            ("API Quota Limits", "Free-tier Gemini 429 throttling triggers local fallback"),
            ("English Regex Tuning", "Entity patterns optimized for English technical text"),
            ("Diagram Disk Cache", "300-DPI figure storage grows with large PDF sets"),
        ],
        border_color=WARNING,
        title_color=WARNING,
        body_size=12,
    )
    add_bullet_card(
        s13, 6.8, 1.45, 5.88, 5.25,
        "Future Scope",
        [
            ("Local SLM LoRA", "Fine-tune Llama-3-8B / Phi-3 for air-gapped privacy"),
            ("Graph Visualizer", "Interactive force-directed NetworkX node explorer in UI"),
            ("Cross-Doc Linking", "Merge shared entities across multiple PDFs simultaneously"),
            ("Multilingual OCR", "Extend table/figure parsing to non-English documents"),
        ],
        border_color=ACCENT,
        body_size=12,
    )
    add_footer(s13, 13)

    # ==================== SLIDE 14: CONCLUSION & Q&A ====================
    s14 = prs.slides.add_slide(blank)
    set_bg(s14)
    add_header(s14, "13. Conclusion & References")

    add_kpi_box(s14, 0.65, 1.35, 2.8, 1.05, "105", "Verified Cases", PRIMARY)
    add_kpi_box(s14, 3.72, 1.35, 2.8, 1.05, "100%", "Faithfulness", ACCENT)
    add_kpi_box(s14, 6.80, 1.35, 2.8, 1.05, "0.0%", "Hallucination", SKY)
    add_kpi_box(s14, 9.88, 1.35, 2.8, 1.05, "13/13", "Unit Tests Pass", WARNING)

    add_styled_table(
        s14, 0.65, 2.65, 12.03, 3.3,
        ["Ref", "Citation"],
        [
            ["[1]", "P. Lewis et al., 'Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,' NeurIPS, 2020."],
            ["[2]", "V. Karpukhin et al., 'Dense Passage Retrieval for Open-Domain Question Answering,' EMNLP, 2020."],
            ["[3]", "P. Sarthi et al., 'RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval,' ICLR, 2024."],
            ["[4]", "A. Asai et al., 'Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection,' ICLR, 2024."],
            ["[5]", "D. Edge et al., 'From Local to Global: A Graph RAG Approach to Query-Focused Summarization,' TACL, 2026."],
        ],
        font_size=10.5,
    )

    add_bullet_card(
        s14, 0.65, 6.1, 12.03, 0.8,
        "Thank You!  —  Questions & Live Demo: http://127.0.0.1:8765/app/",
        [],
        border_color=ACCENT,
        title_color=ACCENT,
    )
    add_footer(s14, 14)

    try:
        prs.save(str(OUT_PPTX))
        print(f"Successfully generated visual bullet+table End-Sem PPTX: {OUT_PPTX}")
    except PermissionError:
        alt_pptx = ROOT / "End_Sem_Presentation_Improved_Multimodal_GraphRAG_v2.pptx"
        prs.save(str(alt_pptx))
        print(f"Original PPTX was open in PowerPoint; saved visual End-Sem PPTX to: {alt_pptx}")


if __name__ == "__main__":
    main()
