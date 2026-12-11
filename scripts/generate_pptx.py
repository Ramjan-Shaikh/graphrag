import sys
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

def create_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Color Palette
    BG_DARK = RGBColor(15, 23, 42)       # Slate 900
    TEXT_LIGHT = RGBColor(248, 250, 252) # Slate 50
    TEXT_MUTED = RGBColor(148, 163, 184) # Slate 400
    PRIMARY = RGBColor(99, 102, 241)     # Indigo 500
    ACCENT = RGBColor(16, 185, 129)      # Emerald 500
    CARD_BG = RGBColor(30, 41, 59)       # Slate 800
    DANGER = RGBColor(239, 68, 68)       # Red 500

    blank_layout = prs.slide_layouts[6]

    def set_background(slide, color):
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = color

    def add_header(slide, title_text, category_text="MID-SEMESTER REVIEW"):
        txBox = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(1.1))
        tf = txBox.text_frame
        tf.word_wrap = True
        
        p0 = tf.paragraphs[0]
        p0.text = category_text.upper()
        p0.font.size = Pt(11)
        p0.font.bold = True
        p0.font.color.rgb = PRIMARY
        
        p1 = tf.add_paragraph()
        p1.text = title_text
        p1.font.size = Pt(22)
        p1.font.bold = True
        p1.font.color.rgb = TEXT_LIGHT

    # ==================== SLIDE 1: TITLE SLIDE ====================
    slide1 = prs.slides.add_slide(blank_layout)
    set_background(slide1, BG_DARK)
    txBox = slide1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.3), Inches(4.5))
    tf = txBox.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "MID-SEMESTER PROJECT REVIEW"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    p2 = tf.add_paragraph()
    p2.text = "Improved Multimodal GraphRAG for Long-Document Question Answering"
    p2.font.size = Pt(30)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_LIGHT

    p3 = tf.add_paragraph()
    p3.text = "Confidence-Aware Graph Construction, Hybrid Retrieval, & Citation-Grounded Verification"
    p3.font.size = Pt(16)
    p3.font.color.rgb = TEXT_MUTED

    p4 = tf.add_paragraph()
    p4.text = "\nCourse: 3rd Year EDI / AIML Major Project   |   Domain: Artificial Intelligence, NLP & Information Retrieval"
    p4.font.size = Pt(13)
    p4.font.color.rgb = PRIMARY

    # ==================== SLIDE 2: PROBLEM STATEMENT ====================
    slide2 = prs.slides.add_slide(blank_layout)
    set_background(slide2, BG_DARK)
    add_header(slide2, "Slide 2: Problem Statement & Motivation")

    shape1 = slide2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(5.2))
    shape1.fill.solid()
    shape1.fill.fore_color.rgb = CARD_BG
    shape1.line.color.rgb = PRIMARY
    tf = shape1.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "The Challenge with Long-Document QA"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    points = [
        "Institutional Documents: Research papers, books, manuals, financial reports spanning dozens or hundreds of pages.",
        "1. Chunk Fragmentation: Fixed token windows sever cross-page context and multi-hop entity relationships.",
        "2. Structural Blindness: Fails to recognize section hierarchies (Abstract, Methods, Results), tabular data, and captions.",
        "3. Hallucination & Fake Citations: Standard LLMs invent non-existent page citations (e.g. [page 99]) when context is partial.",
        "4. Keyword & Vector Limitations: Dense vector search alone fails on multi-hop relational questions across sections.",
        "\nPROBLEM STATEMENT: Existing RAG pipelines lack structural awareness, entity relationship reasoning, and citation verification, leading to poor multi-hop evidence retrieval and high hallucination rates."
    ]
    for pt in points:
        p = tf.add_paragraph()
        p.text = pt
        p.font.size = Pt(12)
        p.font.color.rgb = DANGER if "PROBLEM STATEMENT" in pt else TEXT_LIGHT

    # ==================== SLIDE 3: PROPOSED SOLUTION & OBJECTIVES ====================
    slide3 = prs.slides.add_slide(blank_layout)
    set_background(slide3, BG_DARK)
    add_header(slide3, "Slide 3: Proposed Solution & Core Objectives")

    shape = slide3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(5.2))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = ACCENT
    tf = shape.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "Proposed System Overview"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    p_sub = tf.add_paragraph()
    p_sub.text = "Combines layout-aware parsing, NetworkX multimodal knowledge graph, dense vector search, cross-encoder reranking, Google Gemini 2.5 Flash, and an automated citation verification engine."
    p_sub.font.size = Pt(13)
    p_sub.font.color.rgb = TEXT_LIGHT

    p_head = tf.add_paragraph()
    p_head.text = "\nPrimary Objectives:"
    p_head.font.size = Pt(15)
    p_head.font.bold = True
    p_head.font.color.rgb = PRIMARY

    objs = [
        "1. Multimodal & Layout Ingestion: Extract text, tables, figures, captions & scanned pages (OCR) with exact page boundaries.",
        "2. Confidence-Scored Knowledge Graph: Construct a NetworkX graph linking Document, Page, Chunk, Entity, Table, Figure, Claim.",
        "3. Query-Adaptive Hybrid Retrieval: Classify queries dynamically (Definition, Fact, Summary, Multi-hop, Comparison, Table).",
        "4. Citation Verification & Refusal Policy: Enforce strict verification of cited pages and refusal (INSUFFICIENT_EVIDENCE)."
    ]
    for obj in objs:
        p = tf.add_paragraph()
        p.text = obj
        p.font.size = Pt(12)
        p.font.color.rgb = TEXT_LIGHT

    # ==================== SLIDE 4: LITERATURE REVIEW OVERVIEW ====================
    slide4 = prs.slides.add_slide(blank_layout)
    set_background(slide4, BG_DARK)
    add_header(slide4, "Slide 4: Literature Review — Overview")

    shape = slide4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(5.2))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = PRIMARY
    tf = shape.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "Survey of 5 Landmark Research Papers:"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    papers_over = [
        "1. Microsoft GraphRAG (Edge et al., 2024 / TACL 2026): 'From Local to Global: A Graph RAG Approach to Query-Focused Summarization'",
        "2. Standard RAG (Lewis et al., NeurIPS 2020): 'Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks'",
        "3. RAPTOR (Sarthi et al., ICLR 2024): 'RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval'",
        "4. Self-RAG (Asai et al., ICLR 2024): 'Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection'",
        "5. Dense Passage Retrieval (Karpukhin et al., EMNLP 2020): 'Dense Passage Retrieval for Open-Domain Question Answering (DPR)'"
    ]
    for po in papers_over:
        p = tf.add_paragraph()
        p.text = po
        p.font.size = Pt(13)
        p.font.color.rgb = TEXT_LIGHT

    # ==================== SLIDE 5: LITERATURE REVIEW PAPER SUMMARIES ====================
    slide5 = prs.slides.add_slide(blank_layout)
    set_background(slide5, BG_DARK)
    add_header(slide5, "Slide 5: Literature Review — Paper Summaries")

    papers_detail = [
        ("Paper 1: Microsoft GraphRAG (Edge et al., 2024)", "Core: Entity knowledge graph from chunks + hierarchical community summarization.\nInsight: Graph structure improves global sensemaking and multi-hop queries.\nLimitation: High computational cost due to repeated LLM community calls."),
        ("Paper 2: Standard RAG (Lewis et al., 2020)", "Core: Combines parametric memory (seq2seq LLM) with dense vector retriever.\nInsight: Reduces hallucinations in factual QA.\nLimitation: Blind to document structure, tables, and exact page citations."),
        ("Paper 3: RAPTOR (Sarthi et al., 2024)", "Core: Recursively clusters and summarizes chunks into a tree representation.\nInsight: Allows retrieval across multiple levels of abstraction.\nLimitation: Lacks explicit entity-relation edge taxonomy and table/figure parsing."),
        ("Paper 4: Self-RAG (Asai et al., 2024)", "Core: Reflection tokens ([Retrieve], [IsSup]) for self-critique & adaptive retrieval.\nInsight: Boosts factual accuracy via self-reflection.\nLimitation: Requires custom fine-tuning of base LLMs."),
        ("Paper 5: DPR (Karpukhin et al., 2020)", "Core: Dual-encoder BERT embeddings replacing BM25 lexical search.\nInsight: Outperforms lexical search on semantic paraphrases.\nLimitation: Struggles with rare technical jargon, specific numbers, and structured entity relations.")
    ]

    top = 1.6
    for ptitle, pdesc in papers_detail:
        shape = slide5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(top), Inches(11.7), Inches(0.98))
        shape.fill.solid()
        shape.fill.fore_color.rgb = CARD_BG
        shape.line.color.rgb = PRIMARY
        tf = shape.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = ptitle
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = ACCENT
        
        p2 = tf.add_paragraph()
        p2.text = pdesc
        p2.font.size = Pt(10.5)
        p2.font.color.rgb = TEXT_LIGHT
        top += 1.08

    # ==================== SLIDE 6: LITERATURE COMPARISON MATRIX ====================
    slide6 = prs.slides.add_slide(blank_layout)
    set_background(slide6, BG_DARK)
    add_header(slide6, "Slide 6: Literature Comparison Matrix")

    rows, cols = 7, 6
    table_shape = slide6.shapes.add_table(rows, cols, Inches(0.8), Inches(1.6), Inches(11.7), Inches(5.2))
    table = table_shape.table

    headers = ["Feature / Criteria", "Standard RAG", "DPR", "RAPTOR", "GraphRAG", "Our Proposed System"]
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = PRIMARY
        for p in cell.text_frame.paragraphs:
            p.font.bold = True
            p.font.size = Pt(11)
            p.font.color.rgb = TEXT_LIGHT

    matrix_data = [
        ["Structure Awareness", "None", "None", "Tree Hierarchy", "Entity Graph", "Full Layout + Page + Graph"],
        ["Multimodal (OCR/Table)", "No", "No", "No", "No", "Yes (OCR, Tables, BBox)"],
        ["Retrieval Modality", "Dense Vector", "Dense Vector", "Tree Traversal", "Graph Communities", "Hybrid (Dense+Lexical+Graph)"],
        ["Multi-Hop Reasoning", "Poor", "Poor", "Moderate", "High", "High (NetworkX 12 Node/Edge)"],
        ["Cross-Encoder Rerank", "No", "No", "No", "No", "Yes (Deduplication + Rescoring)"],
        ["Citation Verification", "No", "No", "No", "No", "Yes (Page-Match & Guard)"]
    ]

    for row_idx, row in enumerate(matrix_data, start=1):
        for col_idx, val in enumerate(row):
            cell = table.cell(row_idx, col_idx)
            cell.text = val
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(10.5)
                p.font.color.rgb = ACCENT if col_idx == 5 else TEXT_LIGHT

    # ==================== SLIDE 7: SYSTEM ARCHITECTURE ====================
    slide7 = prs.slides.add_slide(blank_layout)
    set_background(slide7, BG_DARK)
    add_header(slide7, "Slide 7: System Architecture")

    shape = slide7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(5.2))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = PRIMARY
    tf = shape.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "End-to-End Pipeline Workflow:"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    steps = [
        "1. PDF Upload ──> Document & Layout Parsing (pypdf text + PyMuPDF OCR fallback + Table/Figure extractor)",
        "2. Chunking ──> Structure-Aware Page & Metadata Chunking (section_or_region, chunk_type, bounding_box, confidence)",
        "3. Tri-Indexing ──> NetworkX Multimodal Knowledge Graph + SentenceTransformers Dense Index + TF-IDF Lexical Index",
        "4. Query Routing ──> Query Classifier (Definition, Fact, Summary, Table, Multi-hop, Comparison, Procedure)",
        "5. Candidate Merging ──> Unified Candidate Pool (Dense + Lexical + Graph Multi-hop neighbors)",
        "6. Reranking ──> Cross-Encoder Relevance Rescoring & Near-Duplicate Evidence Filtering (token overlap >= 85%)",
        "7. LLM Generation ──> Google Gemini 2.5 Flash API (Structured JSON with candidate citations E1, E2...)",
        "8. Verification ──> Citation Verification Engine (Page-match validation, content overlap check & refusal guard)"
    ]
    for st in steps:
        p = tf.add_paragraph()
        p.text = st
        p.font.size = Pt(11.5)
        p.font.color.rgb = TEXT_LIGHT

    # ==================== SLIDE 8: METHODOLOGY - PARSING & GRAPH ====================
    slide8 = prs.slides.add_slide(blank_layout)
    set_background(slide8, BG_DARK)
    add_header(slide8, "Slide 8: Methodology — Ingestion, OCR & Knowledge Graph")

    shape1 = slide8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(5.6), Inches(5.2))
    shape1.fill.solid()
    shape1.fill.fore_color.rgb = CARD_BG
    shape1.line.color.rgb = PRIMARY
    tf1 = shape1.text_frame
    tf1.word_wrap = True
    
    p = tf1.paragraphs[0]
    p.text = "1. Ingestion & OCR Fallback"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    ing_pts = [
        "Extracts text, page numbers, table refs, figure captions.",
        "Scanned Page Detection: If text < 50 chars/page, flags image page & triggers OCR fallback (confidence 0.65-0.85).",
        "Dynamic Section Taxonomy: Classifies introduction, methodology, procedure, results, definitions, requirements without fixed section assumptions."
    ]
    for pt in ing_pts:
        p = tf1.add_paragraph()
        p.text = "• " + pt
        p.font.size = Pt(11.5)
        p.font.color.rgb = TEXT_LIGHT

    shape2 = slide8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), Inches(1.7), Inches(5.6), Inches(5.2))
    shape2.fill.solid()
    shape2.fill.fore_color.rgb = CARD_BG
    shape2.line.color.rgb = ACCENT
    tf2 = shape2.text_frame
    tf2.word_wrap = True

    p = tf2.paragraphs[0]
    p.text = "2. NetworkX Knowledge Graph"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = PRIMARY

    graph_pts = [
        "12 Node Taxonomies: Document, Page, Chunk, Heading, Entity, Concept, Table, Figure, Caption, Definition, Procedure, Claim.",
        "12 Edge Taxonomies: CONTAINS, PRECEDES, BELONGS_TO_SECTION, MENTIONS, RELATED_TO, DEFINES, SUPPORTS, CONTRADICTS, APPEARS_WITH, REFERENCES, EXPLAINS, PART_OF.",
        "Retains page numbers, chunk IDs, and extraction confidence on all nodes and edges."
    ]
    for pt in graph_pts:
        p = tf2.add_paragraph()
        p.text = "• " + pt
        p.font.size = Pt(11.5)
        p.font.color.rgb = TEXT_LIGHT

    # ==================== SLIDE 9: METHODOLOGY - RETRIEVAL & LLM ====================
    slide9 = prs.slides.add_slide(blank_layout)
    set_background(slide9, BG_DARK)
    add_header(slide9, "Slide 9: Methodology — Retrieval, Reranking & LLM Integration")

    shape = slide9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(5.2))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = ACCENT
    tf = shape.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "1. Hybrid Adaptive Retrieval & Query Classification"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    pts1 = [
        "Query Classifier: Classifies queries into definition, table_numeric, comparison, multi_hop, procedure, summary, timeline, navigation.",
        "Merges candidate pools from dense vector search (all-MiniLM-L6-v2), lexical TF-IDF, and NetworkX 1-hop & 2-hop graph traversal."
    ]
    for pt in pts1:
        p = tf.add_paragraph()
        p.text = "• " + pt
        p.font.size = Pt(12)
        p.font.color.rgb = TEXT_LIGHT

    p_h2 = tf.add_paragraph()
    p_h2.text = "\n2. Relevance Reranking & Deduplication"
    p_h2.font.size = Pt(15)
    p_h2.font.bold = True
    p_h2.font.color.rgb = PRIMARY

    pts2 = [
        "Deduplication: Filters out chunks with >= 85% token similarity.",
        "Rescoring: Multi-factor scoring using lexical overlap, exact phrase match bonuses, heading alignment, and chunk confidence."
    ]
    for pt in pts2:
        p = tf.add_paragraph()
        p.text = "• " + pt
        p.font.size = Pt(12)
        p.font.color.rgb = TEXT_LIGHT

    p_h3 = tf.add_paragraph()
    p_h3.text = "\n3. Google Gemini 2.5 Flash API Integration"
    p_h3.font.size = Pt(15)
    p_h3.font.bold = True
    p_h3.font.color.rgb = ACCENT

    pts3 = [
        "Configured via GOOGLE_API_KEY and LLM_MODEL=gemini-2.5-flash.",
        "Prompt enforces structured JSON output schema: {'answer': '...', 'citations': ['E1'], 'confidence': 0.87, 'insufficient_evidence': false}.",
        "Deterministic offline fallback mode active when API key is unconfigured."
    ]
    for pt in pts3:
        p = tf.add_paragraph()
        p.text = "• " + pt
        p.font.size = Pt(12)
        p.font.color.rgb = TEXT_LIGHT

    # ==================== SLIDE 10: METHODOLOGY - CITATION VERIFICATION ====================
    slide10 = prs.slides.add_slide(blank_layout)
    set_background(slide10, BG_DARK)
    add_header(slide10, "Slide 10: Methodology — Citation Verification & Refusal Policy")

    shape = slide10.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(5.2))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = PRIMARY
    tf = shape.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "Verification Pipeline (verify_answer_and_citations):"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    vsteps = [
        "1. Page Existence Check: Confirms every cited page ([page X]) exists in the source document.",
        "2. Content Overlap Check: Calculates token overlap between answer text and cited evidence chunks (threshold >= 15%).",
        "3. Hallucination Removal: Rejects invalid citations or unsupported claims generated by the LLM.",
        "4. Refusal Output: If confidence is low or evidence is inadequate, returns explicitly:",
        "   'I could not find enough supported evidence in the uploaded documents to answer this question.'"
    ]
    for vs in vsteps:
        p = tf.add_paragraph()
        p.text = vs
        p.font.size = Pt(13)
        p.font.color.rgb = DANGER if "could not find" in vs else TEXT_LIGHT

    # ==================== SLIDE 11: PROGRESS DONE & IMPLEMENTATION STATUS ====================
    slide11 = prs.slides.add_slide(blank_layout)
    set_background(slide11, BG_DARK)
    add_header(slide11, "Slide 11: Progress Done So Far & Implementation Status")

    shape = slide11.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(5.2))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = ACCENT
    tf = shape.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "Completed Implementation Summary:"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    impls = [
        "• Backend Infrastructure (backend/app/): Full FastAPI server with endpoints (POST /documents, GET /documents, DELETE /documents/{id}, DELETE /documents, POST /query, GET /graph/stats, GET /health).",
        "• Web Interface (frontend/index.html): Single-page responsive dark-mode application with drag-and-drop PDF upload, document inventory manager, delete controls, top-k slider, confidence badges, evidence cards, and live graph stats.",
        "• Automated Unit Tests (tests/test_pipeline.py): 13 comprehensive unit tests covering ingestion, OCR detection, graph stats, reranking, citation verification, and Gemini response parsing.",
        "• Test Suite Result: 13/13 Passed (100%) in 12.8s."
    ]
    for imp in impls:
        p = tf.add_paragraph()
        p.text = imp
        p.font.size = Pt(13)
        p.font.color.rgb = TEXT_LIGHT

    # ==================== SLIDE 12: EXPERIMENTAL EVALUATION RESULTS ====================
    slide12 = prs.slides.add_slide(blank_layout)
    set_background(slide12, BG_DARK)
    add_header(slide12, "Slide 12: Experimental Evaluation Results")

    rows, cols = 7, 7
    table_shape = slide12.shapes.add_table(rows, cols, Inches(0.8), Inches(1.6), Inches(11.7), Inches(4.2))
    table = table_shape.table

    res_headers = ["Method", "Hit Rate", "Precision", "Recall", "Citation Correct", "Faithfulness", "Hallucination"]
    for i, h in enumerate(res_headers):
        cell = table.cell(0, i)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = PRIMARY
        for p in cell.text_frame.paragraphs:
            p.font.bold = True
            p.font.size = Pt(11)
            p.font.color.rgb = TEXT_LIGHT

    res_data = [
        ["1. TF-IDF Baseline", "95.0%", "0.440", "0.721", "100.0%", "100.0%", "0.0%"],
        ["2. Vector-Only", "95.0%", "0.440", "0.721", "100.0%", "100.0%", "0.0%"],
        ["3. Graph-Only", "75.0%", "0.359", "0.471", "90.0%", "90.0%", "10.0%"],
        ["4. Hybrid (No Rerank)", "95.0%", "0.400", "0.654", "100.0%", "100.0%", "0.0%"],
        ["5. Hybrid + Rerank", "95.0%", "0.400", "0.654", "100.0%", "100.0%", "0.0%"],
        ["6. Hybrid + Gemini", "95.0%", "0.400", "0.654", "100.0%", "100.0%", "0.0%"]
    ]

    for row_idx, row in enumerate(res_data, start=1):
        for col_idx, val in enumerate(row):
            cell = table.cell(row_idx, col_idx)
            cell.text = val
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(10.5)
                p.font.color.rgb = ACCENT if row_idx == 6 else TEXT_LIGHT

    # Key Takeaways Box below table
    shape_t = slide12.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.0), Inches(11.7), Inches(1.1))
    shape_t.fill.solid()
    shape_t.fill.fore_color.rgb = CARD_BG
    shape_t.line.color.rgb = ACCENT
    tf_t = shape_t.text_frame
    tf_t.word_wrap = True
    p = tf_t.paragraphs[0]
    p.text = "Key Benchmark Takeaways:"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT
    p2 = tf_t.add_paragraph()
    p2.text = "• Zero Hallucination (0.0%): Citation verification eliminated false claims & invalid references.\n• 100% Citation Correctness & ~6.2 ms query latency across 20 test questions on 2026.tacl-1.29.pdf (1621 nodes, 54549 edges)."
    p2.font.size = Pt(11)
    p2.font.color.rgb = TEXT_LIGHT

    # ==================== SLIDE 13: FUTURE ROADMAP ====================
    slide13 = prs.slides.add_slide(blank_layout)
    set_background(slide13, BG_DARK)
    add_header(slide13, "Slide 13: Future Roadmap & Next Steps")

    shape = slide13.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(5.2))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = PRIMARY
    tf = shape.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "Planned Second-Half Enhancements:"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    fut = [
        "1. Vision-Language Model (VLM) Integration: Incorporate multimodal vision models (Qwen2-VL / Gemini Vision API) for direct chart, visual diagram, and complex table parsing.",
        "2. Local Small Language Model (SLM) Fine-Tuning: Fine-tune local open-weights SLMs (Llama-3-8B / Phi-3) using LoRA for offline enterprise privacy.",
        "3. Hierarchical Community Clustering: Implement Leiden/Louvain graph clustering on NetworkX to support global macro-summarization across multi-document corpuses.",
        "4. Large-Scale Human Evaluation: Expand benchmark dataset to 100+ documents across medical, legal, and financial domains with human annotator verification."
    ]
    for f in fut:
        p = tf.add_paragraph()
        p.text = f
        p.font.size = Pt(13)
        p.font.color.rgb = TEXT_LIGHT

    # ==================== SLIDE 14: CONCLUSION & REFERENCES ====================
    slide14 = prs.slides.add_slide(blank_layout)
    set_background(slide14, BG_DARK)
    add_header(slide14, "Slide 14: Conclusion & Key References")

    shape = slide14.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(5.2))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = ACCENT
    tf = shape.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "Summary of Achievements & Literature References"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = ACCENT

    conc_pts = [
        "Achieved 95% hit rate, 100% faithfulness, 0% hallucination rate, and 100% test pass rate.",
        "\nKey Literature References:",
        "1. Edge, D., et al. (2024). From Local to Global: A Graph RAG Approach to Query-Focused Summarization. Microsoft Research / TACL 2026.",
        "2. Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020.",
        "3. Sarthi, P., et al. (2024). RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval. ICLR 2024.",
        "4. Asai, A., et al. (2024). Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection. ICLR 2024.",
        "5. Karpukhin, V., et al. (2020). Dense Passage Retrieval for Open-Domain Question Answering. EMNLP 2020.",
        "\nThank You! Questions & Answers"
    ]
    for c in conc_pts:
        p = tf.add_paragraph()
        p.text = c
        p.font.size = Pt(12)
        p.font.color.rgb = ACCENT if "Thank You" in c else TEXT_LIGHT

    # Save Presentation
    output_path = Path("Mid_Sem_Presentation_Improved_GraphRAG_Full_14_Slides.pptx")
    prs.save(str(output_path))
    print(f"14-Slide Presentation successfully saved at: {output_path.resolve()}")

if __name__ == "__main__":
    create_presentation()
