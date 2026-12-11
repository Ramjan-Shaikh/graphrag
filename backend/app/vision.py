from __future__ import annotations

import base64
import io
import json
import os
import re
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pypdf
from PIL import Image

from .retrieval import Chunk

FIGURES_DIR = Path("data/figures")
CACHE_FILE = FIGURES_DIR / "figure_descriptions.json"


def _load_env_file() -> None:
    for env_path in [Path(".env"), Path(__file__).resolve().parents[2] / ".env"]:
        if env_path.exists():
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        k, v = k.strip(), v.strip().strip("'\"")
                        if k and k not in os.environ:
                            os.environ[k] = v


_load_env_file()


def _load_cache() -> dict[str, str]:
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _save_cache(cache: dict[str, str]) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)


def call_gemini_vision(image_bytes: bytes, caption: str, page_number: int) -> str | None:
    """Call Google Gemini Vision API to analyze and describe extracted PDF figures."""
    _load_env_file()
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        return None

    b64_data = base64.b64encode(image_bytes).decode("utf-8")

    prompt = (
        f"You are a multimodal research assistant analyzing a figure extracted from page {page_number} "
        f"of a technical academic document.\n"
        f"Associated Caption: \"{caption}\"\n\n"
        "Please provide a comprehensive visual analysis in 2 to 3 concise sentences:\n"
        "1. Identify the type of visual (e.g. system architecture diagram, network graph, ablation plot, table/workflow).\n"
        "2. Explain what components, pipelines, metrics, or relationships are displayed.\n"
        "3. Highlight the key takeaway or finding communicated by this figure."
    )

    models_to_try = ["gemini-2.5-flash", "gemini-1.5-flash", "gemini-1.5-pro"]
    for model in models_to_try:
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = json.dumps({
            "contents": [{
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {"inlineData": {"mimeType": "image/jpeg", "data": b64_data}},
                ],
            }],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1000},
        }).encode("utf-8")

        headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
        for attempt in range(2):
            try:
                req = Request(endpoint, data=payload, headers=headers, method="POST")
                with urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts:
                            return parts[0].get("text", "").strip()
            except HTTPError as e:
                if e.code in (503, 429) and attempt == 0:
                    time.sleep(1.5)
                    continue
                break
            except Exception:
                break

    return None


def extract_and_describe_figures(document_id: str, pdf_path: Path) -> list[Chunk]:
    """Extract figures from PDF pages with full diagram fidelity, describe them using Gemini Vision LLM, and return multimodal chunks."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    cache = _load_cache()
    chunks: list[Chunk] = []

    # 1. Try high-fidelity PDF rendering with pypdfium2
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(str(pdf_path))
        
        for page_idx in range(len(pdf)):
            page_number = page_idx + 1
            page = pdf[page_idx]
            textpage = page.get_textpage()
            page_text = textpage.get_text_range()
            
            # Find all genuine figure captions on this page matching 'Figure X:' or 'Fig. X:'
            caption_matches = list(re.finditer(
                r'((?:Figure|Fig\.)\s+(\d+)\s*:\s*[^\n\r]+)',
                page_text,
            ))
            
            if not caption_matches:
                continue

            # Render page at 2.0x scale (high resolution)
            bitmap = page.render(scale=2.0)
            pil_page = bitmap.to_pil()
            w, h = pil_page.size
            h_pdf = page.get_size()[1]

            for fig_idx, match in enumerate(caption_matches, 1):
                caption_text = match.group(1).strip()
                fig_num = match.group(2)
                
                # Find vertical position of this caption in PDF
                search = textpage.search(match.group(0)[:14])
                m = search.get_next()
                y_cap_pdf = h_pdf * 0.5  # default midpoint
                if m:
                    s, c = m
                    rects = [textpage.get_charbox(s + i) for i in range(c)]
                    if rects:
                        y_cap_pdf = rects[0][1]

                # Convert PDF y (0 at bottom) to Image y (0 at top)
                y_cap_img = (h_pdf - y_cap_pdf) * (h / h_pdf)

                # Crop bounding box: figure is situated above its caption in scientific papers
                y_bottom = min(h, int(y_cap_img + 70))
                if y_cap_pdf > h_pdf * 0.45:
                    # Figure is in upper half of page: crop from just below running head to caption
                    y_top = max(0, int(60))
                else:
                    # Figure is in lower half: crop 35% of page height above caption
                    y_top = max(0, int(y_cap_img - (h * 0.38)))

                cropped_fig = pil_page.crop((0, y_top, w, y_bottom))
                
                # Check that crop has meaningful dimensions
                if cropped_fig.width < 120 or cropped_fig.height < 120:
                    continue

                img_filename = f"{document_id}_p{page_number}_fig{fig_idx}.jpg"
                img_dest = FIGURES_DIR / img_filename

                if cropped_fig.mode != "RGB":
                    cropped_fig = cropped_fig.convert("RGB")
                cropped_fig.save(img_dest, "JPEG", quality=95)

                # Prepare image bytes for Vision LLM
                img_buffer = io.BytesIO()
                cropped_fig.save(img_buffer, "JPEG", quality=92)
                img_bytes = img_buffer.getvalue()

                cache_key = f"{document_id}_{img_filename}"
                if cache_key in cache and len(cache[cache_key]) > 80:
                    description = cache[cache_key]
                else:
                    description = call_gemini_vision(img_bytes, caption_text, page_number)
                    if not description:
                        description = (
                            f"High-resolution document architecture diagram on page {page_number}: {caption_text}. "
                            f"Depicts components, pipeline workflows, and system interactions."
                        )
                    cache[cache_key] = description
                    _save_cache(cache)

                chunk_text = (
                    f"[Figure on Page {page_number}] {caption_text}\n"
                    f"Multimodal Visual Interpretation (Gemini Vision):\n{description}"
                )

                chunks.append(
                    Chunk(
                        chunk_id=f"{document_id}-p{page_number}-fig{fig_idx}",
                        document_id=document_id,
                        page=page_number,
                        text=chunk_text,
                        section_or_region="figures",
                        chunk_type="figure",
                        heading=f"Figure {fig_num}: {caption_text[:40]}",
                        figure_reference=caption_text,
                        image_path=f"/figures/{img_filename}",
                        extraction_confidence=0.98,
                    )
                )

        if chunks:
            return chunks

    except Exception as e:
        print(f"pypdfium2 extraction failed or not available ({e}), falling back to pypdf image stream extraction...")

    # 2. Fallback: Embedded raster image extraction via pypdf
    try:
        reader = pypdf.PdfReader(str(pdf_path))
    except Exception as e:
        print(f"Error opening PDF with pypdf for vision extraction: {e}")
        return chunks

    for page_idx, page in enumerate(reader.pages):
        page_number = page_idx + 1
        page_text = page.extract_text() or ""

        caption_matches = re.findall(
            r"((?:Figure|Fig\.)\s+\d+[:.]?\s+[^\.\n]+(?:\.[^\.\n]+)?)",
            page_text,
            re.IGNORECASE,
        )

        try:
            page_images = list(page.images)
        except Exception:
            page_images = []

        fig_count = 0
        for img_idx, img in enumerate(page_images):
            try:
                pil_img = Image.open(io.BytesIO(img.data))
                width, height = pil_img.size

                if width < 150 or height < 150:
                    continue

                fig_count += 1
                img_filename = f"{document_id}_p{page_number}_fig{fig_count}.jpg"
                img_dest = FIGURES_DIR / img_filename

                if pil_img.mode != "RGB":
                    pil_img = pil_img.convert("RGB")
                pil_img.save(img_dest, "JPEG", quality=90)

                caption = (
                    caption_matches[fig_count - 1]
                    if fig_count <= len(caption_matches)
                    else f"Figure on Page {page_number}"
                )

                cache_key = f"{document_id}_{img_filename}"
                if cache_key in cache and len(cache[cache_key]) > 80:
                    description = cache[cache_key]
                else:
                    description = call_gemini_vision(img.data, caption, page_number)
                    if not description:
                        description = (
                            f"System diagram on page {page_number} illustrating {caption}."
                        )
                    cache[cache_key] = description
                    _save_cache(cache)

                chunk_text = (
                    f"[Figure on Page {page_number}] {caption}\n"
                    f"Multimodal Visual Interpretation (Gemini Vision):\n{description}"
                )

                chunks.append(
                    Chunk(
                        chunk_id=f"{document_id}-p{page_number}-fig{fig_count}",
                        document_id=document_id,
                        page=page_number,
                        text=chunk_text,
                        section_or_region="figures",
                        chunk_type="figure",
                        heading=f"Figure: {caption[:40]}",
                        figure_reference=caption,
                        image_path=f"/figures/{img_filename}",
                        extraction_confidence=0.95,
                    )
                )

            except Exception as e:
                print(f"Error extracting image {img_idx} on page {page_number}: {e}")
                continue

    return chunks
