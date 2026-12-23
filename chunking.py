"""
Chunking strategy: fixed-size character windows with overlap, snapped to the
nearest whitespace so words aren't sliced in half.

Why this, and not sentence/semantic chunking:
  - Deterministic and fast - no extra model or NLP library needed.
  - Overlap (default 120 of 800 chars) means an answer-bearing sentence that
    sits near a boundary still appears whole in at least one chunk.
  - It's intentionally naive: for structured content (code, tables, nested
    lists) it will cut through logical units. A production version would use
    a recursive splitter that prefers paragraph/sentence boundaries first and
    only falls back to hard character limits (this is noted in the README).
"""
from app.config import settings


def chunk_text(text: str, chunk_size: int | None = None, overlap: int | None = None) -> list[str]:
    chunk_size = chunk_size or settings.CHUNK_SIZE_CHARS
    overlap = overlap if overlap is not None else settings.CHUNK_OVERLAP_CHARS

    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        if end < n:
            # snap forward to the next whitespace so we don't cut a word in half
            snap = text.rfind(" ", start, end)
            if snap != -1 and snap > start:
                end = snap
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = max(end - overlap, start + 1)  # guarantee forward progress
    return chunks
