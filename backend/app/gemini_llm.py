from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

_CIRCUIT_BREAKER_UNTIL: float = 0.0

def _load_env_file() -> None:
    for env_path in [Path(".env"), Path(__file__).resolve().parents[2] / ".env"]:
        if env_path.exists():
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        k, v = k.strip(), v.strip().strip("'\"")
                        if k:
                            os.environ[k] = v

_load_env_file()

from .retrieval import Chunk


def _extract_json(text: str) -> dict[str, Any] | None:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def call_gemini_api(
    question: str, evidence: list[tuple[Chunk, float]]
) -> dict[str, Any] | None:
    """Call Google Gemini API (via Google AI Studio endpoint) with evidence grounding.
    
    Reads config strictly from environment variables:
    GOOGLE_API_KEY
    LLM_MODEL (defaults to gemini-2.5-flash)
    """
    global _CIRCUIT_BREAKER_UNTIL
    if time.time() < _CIRCUIT_BREAKER_UNTIL:
        # Fast fallback when API is rate-limited
        return None

    _load_env_file()
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key or not evidence or api_key == "your_gemini_api_key_here":
        return None

    google_mode = bool(os.getenv("GOOGLE_API_KEY")) or not os.getenv("OPENAI_API_KEY")
    model = os.getenv("LLM_MODEL", "gemini-2.5-flash" if google_mode else "gpt-4o-mini")

    evidence_text = "\n\n".join(
        f"[E{i}] Page {chunk.page} ({chunk.chunk_type}):\n{chunk.text}"
        for i, (chunk, _) in enumerate(evidence, 1)
    )

    system_prompt = (
        "You are an expert, strict, citation-grounded document QA assistant.\n\n"
        "## Answer Formatting Rules:\n"
        "1. Write a DETAILED, multi-paragraph answer (at least 150-300 words for methodology/overview questions).\n"
        "2. Structure with markdown formatting inside the JSON 'answer' field:\n"
        "   - Use '## Section Title' for major sections and '### Subsection' for subsections.\n"
        "   - Use '- ' bullet points for listing steps, components, or findings.\n"
        "   - Use '**bold text**' for key terms, module names, and important concepts.\n"
        "   - Use numbered lists '1. ' for sequential steps or procedures.\n"
        "3. For methodology/pipeline/architecture questions:\n"
        "   - Describe EACH major component or module in detail.\n"
        "   - Explain the flow/pipeline step by step.\n"
        "   - Reference figures: 'As illustrated in Figure 1 [E1]...'\n"
        "   - Include experimental setup, datasets, and evaluation approach if available.\n"
        "4. For overview/summary questions, cover: objective, methodology, key findings, and contributions.\n\n"
        "## Citation Rules:\n"
        "5. Answer ONLY using facts present in the provided evidence.\n"
        "6. Do NOT invent facts, entities, relationships, or page numbers.\n"
        "7. Cite evidence inline as [E1], [E2], etc. (individual brackets, NOT grouped like ['E1','E2']).\n"
        "8. Every factual claim MUST have at least one citation.\n"
        "9. If the evidence is insufficient, set 'insufficient_evidence': true.\n\n"
        "## Output Format:\n"
        "Respond ONLY with valid JSON:\n"
        '{"answer": "## Overview\\n\\nThe paper presents... [E1]\\n\\n## Methodology\\n\\n### Triple Extraction\\n\\n- **Module 1**: Description [E2]\\n- **Module 2**: Description [E3]\\n\\n### Evaluation\\n\\nExperiments were conducted... [E4]", "citations": ["E1", "E2", "E3", "E4"], "confidence": 0.85, "insufficient_evidence": false}'
    )

    user_prompt = f"Question: {question}\n\nEvidence:\n{evidence_text}"

    user_parts: list[dict[str, Any]] = [{"text": user_prompt}]

    # Only attach image data if query asks about visual aspects, and at most 1 diagram to save latency
    visual_keywords = ("figure", "fig", "diagram", "pipeline", "architecture", "chart", "plot", "image", "visual")
    is_visual_query = any(k in question.lower() for k in visual_keywords)
    if is_visual_query:
        import base64
        for chunk, _ in evidence:
            if chunk.image_path:
                clean_path = chunk.image_path.lstrip("/\\")
                local_img_path = Path("data") / clean_path if not clean_path.startswith("data") else Path(clean_path)
                if not local_img_path.exists():
                    local_img_path = Path(clean_path)
                if local_img_path.exists():
                    try:
                        img_bytes = local_img_path.read_bytes()
                        if len(img_bytes) < 3_000_000:  # limit to under 3MB
                            b64_img = base64.b64encode(img_bytes).decode("utf-8")
                            user_parts.append({
                                "inlineData": {
                                    "mimeType": "image/jpeg",
                                    "data": b64_img,
                                }
                            })
                            break  # attach at most 1 diagram to keep upload instant
                    except Exception:
                        pass

    if google_mode:
        endpoint = os.getenv(
            "LLM_BASE_URL",
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
        )
        payload = json.dumps({
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": user_parts}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        }).encode("utf-8")
        headers = {"Content-Type": "application/json"}
    else:
        endpoint = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1/chat/completions")
        payload = json.dumps({
            "model": model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
        }).encode("utf-8")
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    try:
        request = Request(endpoint, data=payload, headers=headers, method="POST")
        with urlopen(request, timeout=4.5) as response:
            res_body = json.loads(response.read().decode("utf-8"))

        if google_mode:
            content = "".join(
                part.get("text", "")
                for candidate in res_body.get("candidates", [])
                for part in candidate.get("content", {}).get("parts", [])
            )
        else:
            content = res_body["choices"][0]["message"]["content"]

        parsed = _extract_json(content)
        if not parsed or not isinstance(parsed.get("answer"), str):
            return None

        valid_eids = {f"E{i}" for i in range(1, len(evidence) + 1)}
        raw_citations = parsed.get("citations", [])
        if isinstance(raw_citations, list):
            valid_citations = [c for c in raw_citations if c in valid_eids]
        else:
            valid_citations = []

        is_insufficient = bool(parsed.get("insufficient_evidence", False))
        if not valid_citations and evidence and not is_insufficient:
            valid_citations = ["E1"]

        return {
            "answer": parsed.get("answer", "").strip(),
            "citations": valid_citations,
            "confidence": float(parsed.get("confidence", 0.85 if valid_citations else 0.0)),
            "insufficient_evidence": is_insufficient,
        }
    except Exception as e:
        err_str = str(e)
        if "429" in err_str or "quota" in err_str.lower() or "ResourceExhausted" in err_str:
            _CIRCUIT_BREAKER_UNTIL = time.time() + 60.0
            print(f"[gemini_llm] Gemini rate limit hit (429). Activating 60s fast-fallback mode.")
        return None
