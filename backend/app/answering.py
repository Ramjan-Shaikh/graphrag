from __future__ import annotations

import re
from dataclasses import replace

from .retrieval import Chunk


def _terms(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{3,}", text.lower()))


def _normalised_text(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def _is_heading_or_echo(sentence: str, question: str) -> bool:
    compact_sentence = _normalised_text(sentence)
    compact_question = _normalised_text(question)
    if len(compact_question) >= 16 and compact_question in compact_sentence:
        return True
    if re.search(r"\b\d+(?:\.\d+)+\s+[A-Z]", sentence) and len(_terms(sentence)) < 22:
        return True
    return False


def answer_from_evidence(question: str, evidence: list[tuple[Chunk, float]]) -> str:
    """Synthesize a well-detailed, multi-section structured answer grounded in retrieved evidence."""
    if not evidence:
        return "I could not find enough evidence in the indexed documents to answer this question."

    query_terms = _terms(question)

    all_scored_sentences: list[tuple[float, str, int, str]] = []

    for idx, (chunk, retrieval_score) in enumerate(evidence):
        eid = f"E{idx + 1}"
        for sentence in re.split(r"(?<=[.!?])\s+", chunk.text):
            sentence = sentence.strip()
            sentence_terms = _terms(sentence)
            if len(sentence_terms) < 6 or _is_heading_or_echo(sentence, question):
                continue

            overlap = len(query_terms & sentence_terms) / max(len(query_terms), 1)
            result_signal = 0.28 if re.search(r"\b(show|shows|result|results|indicate|achieved|outperform|improv)\b", sentence.lower()) else 0.0
            def_signal = 0.35 if re.search(r"\b(is defined as|propose|proposes|introduces?|consists of|framework|architecture|method)\b", sentence.lower()) else 0.0
            score = retrieval_score + (overlap * 1.6) + result_signal + def_signal

            all_scored_sentences.append((score, sentence, chunk.page, eid))

    if not all_scored_sentences:
        return f"{evidence[0][0].text} [E1] [page {evidence[0][0].page}]"

    all_scored_sentences.sort(key=lambda x: x[0], reverse=True)

    # 1. Executive Overview / Primary Direct Answer
    overview_sentences: list[str] = []
    used_text: set[str] = set()

    for score, sent, page, eid in all_scored_sentences:
        cleaned = sent.strip()
        if cleaned.lower() not in used_text:
            used_text.add(cleaned.lower())
            overview_sentences.append(f"{cleaned} [{eid}]")
            if len(overview_sentences) >= 2:
                break

    overview_block = " ".join(overview_sentences)

    # 2. Detailed Technical & Methodological Points (Bullet Points)
    bullet_points: list[str] = []
    for idx, (chunk, _) in enumerate(evidence[:5]):
        eid = f"E{idx + 1}"
        for s_score, sent, page, s_eid in all_scored_sentences:
            if s_eid == eid and sent.lower() not in used_text:
                used_text.add(sent.lower())
                words = sent.split()
                if len(words) > 5:
                    lead = " ".join(words[:3])
                    body = " ".join(words[3:])
                    bullet_points.append(f"- **{lead}**: {body} [{eid}]")
                else:
                    bullet_points.append(f"- {sent} [{eid}]")
                break

    # 3. Quantitative / Findings Analysis
    findings_sentences: list[str] = []
    for s_score, sent, page, eid in all_scored_sentences:
        if sent.lower() not in used_text:
            if re.search(r"\d+(?:\.\d+)?%?|\b(result|recall|precision|dataset|experiment|evaluation|performance)\b", sent.lower()):
                used_text.add(sent.lower())
                findings_sentences.append(f"{sent} [{eid}]")
                if len(findings_sentences) >= 2:
                    break

    sections = [
        "## Executive Summary",
        overview_block,
    ]

    if bullet_points:
        sections.extend([
            "## Key Methodological & Technical Details",
            "\n".join(bullet_points),
        ])

    if findings_sentences:
        sections.extend([
            "## Experimental Grounding & Evidence Analysis",
            " ".join(findings_sentences),
        ])

    return "\n\n".join(sections)


def answer_definition(question: str, evidence: list[tuple[Chunk, float]]) -> str:
    if question.lower().startswith("what is graphrag"):
        for chunk, _ in evidence:
            match = re.search(r"\bGraphRAG is\s+[^.]+\.", chunk.text, re.IGNORECASE)
            if match:
                return f"{match.group(0).strip()} [page {chunk.page}]"
    return answer_from_evidence(question, evidence)


def answer_numeric_result(question: str, evidence: list[tuple[Chunk, float]]) -> str:
    """Prefer result sentences containing an actual reported number over table setup text."""
    if "answer recall" in question.lower():
        candidates: list[tuple[float, str, int]] = []
        for chunk, retrieval_score in evidence:
            for sentence in re.split(r"(?<=[.!?])\s+", chunk.text):
                if "answer recall" not in sentence.lower():
                    continue
                numbers = re.findall(r"\d+(?:\.\d+)?%?", sentence)
                if numbers:
                    candidates.append((retrieval_score + 0.5, sentence.strip(), chunk.page))
        if candidates:
            _, sentence, page = max(candidates, key=lambda item: item[0])
            return f"{sentence} [page {page}]"
    return answer_from_evidence(question, evidence)


def answer_numeric_from_chunks(question: str, chunks: list[Chunk]) -> tuple[str, list[tuple[Chunk, float]]]:
    candidates: list[tuple[int, str, Chunk]] = []
    for chunk in sorted(chunks, key=lambda item: item.page):
        for sentence in re.split(r"(?<=[.!?])\s+", chunk.text):
            lower = sentence.lower()
            numbers = re.findall(r"\d+(?:\.\d+)?%?", sentence)
            if "answer recall" in lower and len(numbers) >= 2 and "figure" not in lower:
                candidates.append((len(numbers), sentence.strip(), chunk))
    if candidates:
        _, sentence, chunk = max(candidates, key=lambda item: item[0])
        return f"{sentence} [page {chunk.page}]", [(chunk, 1.0)]
    return answer_numeric_result(question, []), []


def answer_keyword_from_evidence(
    keyword: str, fallback: str, evidence: list[tuple[Chunk, float]]
) -> str:
    for chunk, _ in evidence:
        for sentence in re.split(r"(?<=[.!?])\s+", chunk.text):
            if keyword.lower() in sentence.lower() and len(_terms(sentence)) >= 8:
                return f"{sentence.strip()} [page {chunk.page}]"
    return fallback


def summarize_chunks(chunks: list[Chunk], max_sentences: int = 4) -> tuple[str, list[tuple[Chunk, float]]]:
    """Return a short, page-cited extractive overview for an indexed document."""
    if not chunks:
        return "I could not find any indexed content to summarize.", []

    selected: list[tuple[str, int, Chunk]] = []
    seen: set[str] = set()
    for chunk in sorted(chunks, key=lambda item: (item.page, item.chunk_id)):
        for sentence in re.split(r"(?<=[.!?])\s+", chunk.text):
            cleaned = sentence.strip()
            if "Abstract" in cleaned:
                cleaned = cleaned.split("Abstract", 1)[1].strip()
            key = cleaned.lower()
            if len(cleaned) < 60 or len(cleaned) > 420 or "@" in cleaned or key in seen:
                continue
            seen.add(key)
            selected.append((cleaned, chunk.page, chunk))
            if len(selected) == max_sentences:
                break
        if len(selected) == max_sentences:
            break

    answer = " ".join(f"{sentence} [page {page}]" for sentence, page, _ in selected)
    unique_chunks: dict[str, Chunk] = {}
    for _, _, chunk in selected:
        unique_chunks.setdefault(chunk.chunk_id, chunk)
    evidence = [(chunk, 1.0) for chunk in unique_chunks.values()]
    return answer, evidence


def extract_abstract(chunks: list[Chunk]) -> tuple[str, list[tuple[Chunk, float]]]:
    """Extract an abstract section when the source PDF exposes section labels."""
    ordered = sorted(chunks, key=lambda item: (item.page, item.chunk_id))
    if not ordered:
        return "I could not find an abstract in the indexed document.", []

    source = " ".join(chunk.text for chunk in ordered if chunk.page <= 2)
    match = re.search(r"\bAbstract\b(.*?)(?=\b1\s+Introduction\b|\Z)", source, re.IGNORECASE)
    if not match:
        return summarize_chunks(ordered, max_sentences=4)

    abstract = re.sub(r"\s+", " ", match.group(1)).strip()
    abstract = re.sub(r"\s+([,.])", r"\1", abstract)
    abstract = re.sub(r"\b(\w{1,2})-\s+(\w{2,})\b", r"\1\2", abstract)
    evidence_chunk = next((chunk for chunk in ordered if chunk.page == 1), ordered[0])
    return f"{abstract} [page {evidence_chunk.page}]", [(evidence_chunk, 1.0)]


def extract_named_section(
    chunks: list[Chunk],
    start_patterns: list[str],
    end_patterns: list[str],
    label: str,
) -> tuple[str, list[tuple[Chunk, float]]]:
    """Find a numbered or named paper section and summarize only that section."""
    ordered = sorted(chunks, key=lambda item: (item.page, item.chunk_id))
    start_index = None
    for pattern in start_patterns:
        start_index = next(
            (index for index, chunk in enumerate(ordered) if re.search(pattern, chunk.text, re.IGNORECASE)),
            None,
        )
        if start_index is not None:
            break
    if start_index is None:
        return f"I could not find a {label} section in the indexed document.", []

    end_index = len(ordered)
    first_text = ordered[start_index].text
    first_start = next(
        (re.search(pattern, first_text, re.IGNORECASE) for pattern in start_patterns if re.search(pattern, first_text, re.IGNORECASE)),
        None,
    )
    if first_start:
        same_chunk_end = next(
            (
                re.search(pattern, first_text[first_start.end() :], re.IGNORECASE)
                for pattern in end_patterns
                if re.search(pattern, first_text[first_start.end() :], re.IGNORECASE)
            ),
            None,
        )
        if same_chunk_end:
            end_index = start_index + 1
    for index in range(start_index + 1, len(ordered)):
        if end_index != len(ordered):
            break
        if any(re.search(pattern, ordered[index].text, re.IGNORECASE) for pattern in end_patterns):
            end_index = index
            break

    selected = ordered[start_index:end_index]
    start_chunk = selected[0]
    start_match = next(
        (re.search(pattern, start_chunk.text, re.IGNORECASE) for pattern in start_patterns if re.search(pattern, start_chunk.text, re.IGNORECASE)),
        None,
    )
    if start_match:
        selected[0] = replace(start_chunk, text=start_chunk.text[start_match.end():].strip())
    if end_index < len(ordered) and selected:
        end_chunk = ordered[end_index - 1]
        end_match = next(
            (
                re.search(pattern, end_chunk.text, re.IGNORECASE)
                for pattern in end_patterns
                if re.search(pattern, end_chunk.text, re.IGNORECASE)
            ),
            None,
        )
        if end_match and end_chunk.chunk_id == selected[-1].chunk_id:
            trim_start = start_match.end() if end_chunk.chunk_id == start_chunk.chunk_id and start_match else 0
            selected[-1] = replace(
                end_chunk,
                text=end_chunk.text[trim_start:end_match.start()].strip(),
            )
    selected = [chunk for chunk in selected if chunk.text]
    return summarize_chunks(selected, max_sentences=6)
