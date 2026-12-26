"""Structure and table-aware Persian chunker (D05) + naive fixed-size chunker for Ablation 4."""
from __future__ import annotations

import re
from typing import Any, Dict, List

from src.data_pipeline.normalizer import normalize_persian

HEADING_RE = re.compile(r"^(#{2,3})\s+(.+)$")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.؟!])\s+")


def _split_into_sections(text: str) -> List[Dict[str, str]]:
    """Split a Markdown document into heading-tagged sections."""
    sections: List[Dict[str, str]] = []
    current_heading = "مقدمه"
    buffer: List[str] = []

    for line in text.splitlines():
        m = HEADING_RE.match(line.strip())
        if m:
            if buffer:
                sections.append({"section": current_heading, "body": "\n".join(buffer).strip()})
                buffer = []
            current_heading = m.group(2).strip()
        else:
            buffer.append(line)

    if buffer:
        sections.append({"section": current_heading, "body": "\n".join(buffer).strip()})
    return [s for s in sections if s["body"]]


def _split_prose_and_tables(body: str) -> List[Dict[str, str]]:
    """Separate Markdown tables from prose blocks so tables are never split mid-row."""
    blocks: List[Dict[str, str]] = []
    current_type: str | None = None
    buf: List[str] = []

    for line in body.splitlines():
        stripped = line.strip()
        is_table_line = stripped.startswith("|") and "|" in stripped[1:]
        block_type = "table" if is_table_line else "prose"
        if current_type is None:
            current_type = block_type
            buf.append(line)
        elif block_type == current_type:
            buf.append(line)
        else:
            content = "\n".join(buf).strip()
            if content:
                blocks.append({"type": current_type, "content": content})
            current_type = block_type
            buf = [line]

    if buf and current_type is not None:
        content = "\n".join(buf).strip()
        if content:
            blocks.append({"type": current_type, "content": content})
    return blocks


def _chunk_prose(text: str, max_chars: int = 580, overlap_chars: int = 80) -> List[str]:
    """Chunk prose cleanly on sentence boundaries without cutting words."""
    if len(text) <= max_chars:
        return [text]

    sentences = SENTENCE_SPLIT_RE.split(text)
    chunks: List[str] = []
    current = ""
    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if not current:
            current = sent
        elif len(current) + 1 + len(sent) <= max_chars:
            current = f"{current} {sent}"
        else:
            chunks.append(current)
            tail = current[-overlap_chars:].strip()
            # Snap tail to word boundary
            if " " in tail:
                tail = tail.split(" ", 1)[1]
            current = f"{tail} {sent}".strip() if len(tail) > 20 else sent
    if current:
        chunks.append(current)
    return chunks


def chunk_document_structure_aware(
    doc: Dict[str, Any],
    max_chars: int = 580,
    overlap_chars: int = 80,
) -> List[Dict[str, Any]]:
    """Chunk a single cleaned document preserving headings and intact Markdown tables (D05)."""
    display_text, _ = normalize_persian(doc["raw_text"], convert_digits_to_ascii=False)
    sections = _split_into_sections(display_text)

    chunks: List[Dict[str, Any]] = []
    seq = 1
    for sec in sections:
        sec_title = sec["section"]
        blocks = _split_prose_and_tables(sec["body"])
        for blk in blocks:
            if blk["type"] == "table":
                pieces = [blk["content"]]
            else:
                pieces = _chunk_prose(blk["content"], max_chars=max_chars, overlap_chars=overlap_chars)
            for piece in pieces:
                full_display = f"{sec_title}\n{piece}".strip()
                norm_text, _ = normalize_persian(full_display, convert_digits_to_ascii=True)
                chunks.append({
                    "chunk_id": f"{doc['doc_id']}-C{seq:02d}",
                    "doc_id": doc["doc_id"],
                    "title": doc["title"],
                    "version": doc["version"],
                    "effective_date": doc["effective_date"],
                    "section": sec_title,
                    "chunk_type": blk["type"],
                    "source_type": doc["source_type"],
                    "access_level": doc["access_level"],
                    "text": full_display,
                    "text_normalized": norm_text,
                })
                seq += 1
    return chunks


def naive_fixed_chunker(raw_docs: List[Dict[str, Any]], chunk_size: int = 240) -> List[Dict[str, Any]]:
    """Naive fixed-length chunker without Persian normalization (strictly for Ablation 4)."""
    chunks: List[Dict[str, Any]] = []
    for doc in raw_docs:
        raw = doc["raw_text"]
        seq = 1
        for i in range(0, len(raw), chunk_size):
            piece = raw[i : i + chunk_size].strip()
            if not piece:
                continue
            chunks.append({
                "chunk_id": f"{doc['doc_id']}-NAIVE-{seq:02d}",
                "doc_id": doc["doc_id"],
                "title": doc["title"],
                "version": doc["version"],
                "effective_date": doc["effective_date"],
                "section": "نامشخص (قطعه‌بندی ثابت)",
                "chunk_type": "prose",
                "source_type": doc["source_type"],
                "access_level": doc["access_level"],
                "text": piece,
                "text_normalized": piece,  # intentionally unnormalized for Ablation 4
            })
            seq += 1
    return chunks
