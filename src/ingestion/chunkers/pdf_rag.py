"""Standard RAG chunking for PDF scriptures (tiktoken 400/50)."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

import tiktoken

from config.constants import MAX_CHUNK_TOKENS, OVERLAP_TOKENS, TIKTOKEN_ENCODING, ScriptureConfig

logger = logging.getLogger(__name__)

_ENC = tiktoken.get_encoding(TIKTOKEN_ENCODING)


def _count_tokens(text: str) -> int:
    return len(_ENC.encode(text))


def _split_text_tokens(text: str, max_tokens: int, overlap: int) -> list[str]:
    tokens = _ENC.encode(text)
    if len(tokens) <= max_tokens:
        return [text]

    parts: list[str] = []
    start = 0
    while start < len(tokens):
        end = min(start + max_tokens, len(tokens))
        parts.append(_ENC.decode(tokens[start:end]))
        if end >= len(tokens):
            break
        start = max(0, end - overlap)
    return parts


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def extract_pdf_text(pdf_path: Path) -> list[tuple[int, str]]:
    """Return (page_number, text) for each non-empty page."""
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise ImportError("Install pymupdf: pip install pymupdf") from exc

    doc = fitz.open(pdf_path)
    pages: list[tuple[int, str]] = []
    for i, page in enumerate(doc, start=1):
        text = (page.get_text("text") or "").strip()
        if text:
            pages.append((i, text))
    doc.close()
    return pages


def chunk_pdf_scripture(cfg: ScriptureConfig) -> list[dict[str, Any]]:
    """
    Extract PDF text and split into token-bounded chunks with page metadata.
    """
    if not cfg.source_path.exists():
        raise FileNotFoundError(f"PDF not found: {cfg.source_path}")

    pages = extract_pdf_text(cfg.source_path)
    if not pages:
        raise ValueError(f"No text extracted from {cfg.source_path}")

    # Build page-aware segments then token-split.
    segments: list[tuple[int, int, str]] = []
    for page_num, page_text in pages:
        for part in _split_text_tokens(page_text, MAX_CHUNK_TOKENS, OVERLAP_TOKENS):
            segments.append((page_num, page_num, part))

    total = len(segments)
    prefix = _slug(cfg.slug).upper().replace("-", "_")
    chunks: list[dict[str, Any]] = []

    for idx, (page_start, page_end, text) in enumerate(segments, start=1):
        chunk_id = f"{prefix}-{idx:05d}"
        chunks.append(
            {
                "chunk_id": chunk_id,
                "text": text,
                "metadata": {
                    "scripture": cfg.slug,
                    "category": cfg.category,
                    "sub_category": cfg.sub_category,
                    "namespace": cfg.namespace,
                    "chunk_type": "passage",
                    "source_file": cfg.source_path.name,
                    "page_start": page_start,
                    "page_end": page_end,
                    "part": idx,
                    "total_parts": total,
                },
            }
        )

    logger.info(
        "PDF chunking complete for %s: %d pages → %d chunks",
        cfg.display_name,
        len(pages),
        len(chunks),
    )
    return chunks
