from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from pypdf import PdfReader
from .retrieval import Chunk

# Dynamic semantic section pattern catalog
SECTION_LABEL_PATTERNS = {
    "introduction": r"\b(1\.?\s*)?(introduction|overview|background|preliminaries)\b",
    "background": r"\b(background|related work|prior work|context)\b",
    "methodology": r"\b(methodology|methods|approach|architecture|system model|proposed method)\b",
    "procedure": r"\b(procedure|implementation|workflow|algorithm|setup|steps)\b",
    "results": r"\b(results|findings|experiments|evaluation|performance)\b",
    "discussion": r"\b(discussion|analysis|ablation|discussion and analysis)\b",
    "conclusion": r"\b(conclusion|concluding remarks|summary)\b",
    "limitations": r"\b(limitations|threats to validity|future work)\b",
    "definitions": r"\b(definitions|notation|terminology|key terms)\b",
    "requirements": r"\b(requirements|specifications|constraints)\b",
    "references": r"\b(references|bibliography)\b",
}


def _detect_section_label(text: str) -> str:
    """Detect dynamic semantic section label from text or heading snippet."""
    first_line = text.split("\n")[0] if text else ""
    for label, pattern in SECTION_LABEL_PATTERNS.items():
        if re.search(pattern, first_line, re.IGNORECASE) or re.search(pattern, text[:150], re.IGNORECASE):
            return label
    return "body"


def _clean_text(text: str) -> str:
    """Clean PDF text artifacts, broken split words, and spaced headings."""
    text = re.sub(r"\b([A-Za-z]{1,2})-\s+([A-Za-z]{2,})\b", r"\1\2", text)
    for heading in (
        "Abstract",
        "Introduction",
        "Background",
        "Methods",
        "Methodology",
        "Approach",
        "Results",
        "Discussion",
        "Conclusion",
        "References",
        "Procedure",
        "Requirements",
        "Definitions",
    ):
        spaced_heading = r"(?<![A-Za-z])" + r"\s+".join(heading) + r"\b"
        text = re.sub(spaced_heading, heading, text, flags=re.IGNORECASE)
    text = re.sub(r"(?<=\d)(?=[A-Z][a-z])", " ", text)
    return text.strip()


def extract_chunks(document_id: str, pdf_path: Path, words_per_chunk: int = 180) -> list[Chunk]:
    chunks: list[Chunk] = []
    sequence = 0

    # Try PyMuPDF (fitz) first for advanced layout & table/figure metadata, fall back to PyPDF
    fitz_doc = None
    try:
        import fitz  # PyMuPDF
        fitz_doc = fitz.open(str(pdf_path))
    except Exception:
        fitz_doc = None

    reader = PdfReader(str(pdf_path))
    total_pages = len(reader.pages)

    current_section = "overview"

    for page_index in range(total_pages):
        page_number = page_index + 1
        page = reader.pages[page_index]

        raw_text = (page.extract_text() or "").strip()
        cleaned_text = _clean_text(raw_text)

        # Check for scanned page / low OCR text
        is_scanned = False
        extraction_confidence = 1.0

        if len(cleaned_text) < 50:  # Potential image-only / scanned page
            is_scanned = True
            extraction_confidence = 0.65  # Flag as low confidence / OCR candidate
            if fitz_doc and page_index < len(fitz_doc):
                fitz_page = fitz_doc[page_index]
                # Extract text using fitz layout blocks
                fitz_text = fitz_page.get_text("text").strip()
                if fitz_text:
                    cleaned_text = _clean_text(fitz_text)
                    extraction_confidence = 0.85
                else:
                    cleaned_text = f"[Scanned Page {page_number} - Image Content Detected]"

        # Check PyMuPDF drawings / images / tables if fitz is available
        table_ref = None
        figure_ref = None
        tables_in_page = []
        figures_in_page = []

        if fitz_doc and page_index < len(fitz_doc):
            fitz_page = fitz_doc[page_index]
            images = fitz_page.get_images()
            if images:
                figure_ref = f"Figure on page {page_number} ({len(images)} image element(s))"
                figures_in_page.append(figure_ref)

            # Table detection heuristic in raw text or block structures
            if "table" in cleaned_text.lower() or "|" in cleaned_text or "\t" in cleaned_text:
                table_ref = f"Table on page {page_number}"
                tables_in_page.append(table_ref)

        # Heading and dynamic section update
        heading_match = re.search(r"^(?:[0-9]\.?[0-9]?\s*)?([A-Z][A-Za-z\s]{3,40})$", cleaned_text.split("\n")[0])
        detected_heading = heading_match.group(1).strip() if heading_match else None
        
        detected_section = _detect_section_label(cleaned_text)
        if detected_section != "body":
            current_section = detected_section

        words = cleaned_text.split()
        if not words:
            continue

        for start in range(0, len(words), words_per_chunk):
            body_words = words[start : start + words_per_chunk]
            body = " ".join(body_words).strip()
            if not body:
                continue

            chunk_type = "text"
            if is_scanned:
                chunk_type = "scanned_text"
            elif "table" in body.lower() and ("|" in body or "col" in body.lower() or "row" in body.lower()):
                chunk_type = "table"
            elif "figure" in body.lower() or "fig." in body.lower():
                chunk_type = "figure_caption"

            chunks.append(
                Chunk(
                    chunk_id=f"{document_id}-p{page_number}-c{sequence}",
                    document_id=document_id,
                    page=page_number,
                    text=body,
                    section_or_region=current_section,
                    chunk_type=chunk_type,
                    heading=detected_heading,
                    table_reference=table_ref,
                    figure_reference=figure_ref,
                    bounding_box=None,
                    extraction_confidence=extraction_confidence,
                )
            )
            sequence += 1

    if fitz_doc:
        fitz_doc.close()

    try:
        from .vision import extract_and_describe_figures
        figure_chunks = extract_and_describe_figures(document_id, pdf_path)
        chunks.extend(figure_chunks)
    except Exception as e:
        print(f"Warning: could not extract figure chunks: {e}")

    return chunks
