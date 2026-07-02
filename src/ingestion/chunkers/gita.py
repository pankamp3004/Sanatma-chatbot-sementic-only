"""Bhagavad Gita verse + commentary chunking (o200k_base tiktoken, 550/50 split)."""

from __future__ import annotations

import logging
from typing import Any

import tiktoken

from config.constants import MAX_CHUNK_TOKENS, OVERLAP_TOKENS, TIKTOKEN_ENCODING
from scripts.chunk_schema import get_text_field

logger = logging.getLogger(__name__)

_ENC = tiktoken.get_encoding(TIKTOKEN_ENCODING)

# Token budget for " | " in bilingual chunks.
_BILINGUAL_SEP_TOKENS = 3


def _count_tokens(text: str) -> int:
    return len(_ENC.encode(text)) if text else 0


def _join_bilingual(hindi: str, english: str) -> str:
    """Build embed text: hindi | english (omit empty side and stray separator)."""
    hindi = hindi.strip()
    english = english.strip()
    if hindi and english:
        return f"{hindi} | {english}"
    return hindi or english


def _paired_lang_budget(max_tokens: int) -> int:
    """Tokens per language in a paired chunk (~223 when max=450)."""
    return (max_tokens - _BILINGUAL_SEP_TOKENS) // 2


def _token_stride(window: int, overlap: int) -> int:
    return max(1, window - overlap)


def _slice_text_by_tokens(text: str, tok_start: int, tok_count: int) -> str:
    """Slice text by token range using character offsets."""
    tokens = _ENC.encode(text)
    if tok_start >= len(tokens) or tok_count <= 0:
        return ""
    tok_end = min(len(tokens), tok_start + tok_count)
    char_start = len(_ENC.decode(tokens[:tok_start]))
    char_end = len(_ENC.decode(tokens[:tok_end]))
    return text[char_start:char_end].strip()


def _split_single_language(
    text: str,
    max_tokens: int,
    overlap: int,
) -> list[str]:
    """Split one language into max_tokens windows with token overlap."""
    text = text.strip()
    if not text:
        return []
    if _count_tokens(text) <= max_tokens:
        return [text]

    tokens = _ENC.encode(text)
    parts: list[str] = []
    stride = _token_stride(max_tokens, overlap)
    pos = 0
    while pos < len(tokens):
        piece = _slice_text_by_tokens(text, pos, max_tokens)
        if not piece:
            break
        parts.append(piece)
        if pos + max_tokens >= len(tokens):
            break
        pos += stride
    return parts


def _split_bilingual_commentary(
    hindi: str,
    english: str,
    max_tokens: int = MAX_CHUNK_TOKENS,
    overlap: int = OVERLAP_TOKENS,
) -> list[str]:
    """
    Paired-window commentary split with equal token budget per language.

    While both languages have content:
      chunk ≈ 223 tokens hindi | 223 tokens english  (~450 total)
      advance both by 223 - 50 = 173 tokens (lockstep overlap)

    When the shorter language finishes, emit single-language tail chunks.
    """
    hindi = hindi.strip()
    english = english.strip()
    if not hindi and not english:
        return []

    if not hindi:
        return _split_single_language(english, max_tokens, overlap)
    if not english:
        return _split_single_language(hindi, max_tokens, overlap)

    combined = _join_bilingual(hindi, english)
    if _count_tokens(combined) <= max_tokens:
        return [combined]

    hi_tok = _ENC.encode(hindi)
    en_tok = _ENC.encode(english)
    per_lang = _paired_lang_budget(max_tokens)
    pair_stride = _token_stride(per_lang, overlap)

    parts: list[str] = []
    hi_pos = 0
    en_pos = 0

    # ── Phase 1: paired chunks (equal tokens per language) ────────────────
    while hi_pos < len(hi_tok) and en_pos < len(en_tok):
        hi_part = _slice_text_by_tokens(hindi, hi_pos, per_lang)
        en_part = _slice_text_by_tokens(english, en_pos, per_lang)
        part = _join_bilingual(hi_part, en_part)
        if part:
            parts.append(part)
        hi_pos += pair_stride
        en_pos += pair_stride

    # ── Phase 2: tail — single language only ────────────────────────────
    while hi_pos < len(hi_tok):
        piece = _slice_text_by_tokens(hindi, hi_pos, max_tokens)
        if not piece:
            break
        parts.append(piece)
        if hi_pos + max_tokens >= len(hi_tok):
            break
        hi_pos += _token_stride(max_tokens, overlap)

    while en_pos < len(en_tok):
        piece = _slice_text_by_tokens(english, en_pos, max_tokens)
        if not piece:
            break
        parts.append(piece)
        if en_pos + max_tokens >= len(en_tok):
            break
        en_pos += _token_stride(max_tokens, overlap)

    return parts


def chunk_verse(verse: dict) -> list[dict[str, Any]]:
    """
    Split one Gita verse record into embeddable chunks.

    Chunk 1 — verse: hindi | english
    Chunk 2+ — commentary: paired hindi | english, then single-language tail
    """
    base_id = verse.get("chunk_id") or (
        f"BG-{verse.get('chapter')}-{verse.get('verse')}"
    )
    meta_base = {
        "scripture": verse.get("scripture", "bhagavad-gita"),
        "category": verse.get("category", "smriti"),
        "sub_category": verse.get("sub_category", "gita"),
        "namespace": verse.get("namespace", "bhagavad-gita"),
        "chapter": verse.get("chapter"),
        "verse": verse.get("verse"),
        "sanskrit_devanagari": get_text_field(verse, "sanskrit_devanagari"),
        "sanskrit_iast": get_text_field(verse, "sanskrit_iast"),
    }

    chunks: list[dict[str, Any]] = []

    hindi = get_text_field(verse, "hindi").strip()
    english = get_text_field(verse, "english").strip()
    verse_text = _join_bilingual(hindi, english)
    if verse_text:
        chunks.append(
            {
                "chunk_id": f"{base_id}-verse",
                "text": verse_text,
                "metadata": {**meta_base, "chunk_type": "verse"},
            }
        )

    hi_comm = get_text_field(verse, "hindi_commentary").strip()
    en_comm = get_text_field(verse, "english_commentary").strip()
    if hi_comm or en_comm:
        comm_parts = _split_bilingual_commentary(
            hi_comm, en_comm, MAX_CHUNK_TOKENS, OVERLAP_TOKENS
        )
        total = len(comm_parts)
        for i, part in enumerate(comm_parts, start=1):
            chunks.append(
                {
                    "chunk_id": f"{base_id}-commentary-{i}",
                    "text": part,
                    "metadata": {
                        **meta_base,
                        "chunk_type": "commentary",
                        "part": i,
                        "total_parts": total,
                    },
                }
            )

    return chunks


def chunk_gita_dataset(verses: list[dict]) -> list[dict[str, Any]]:
    """Process full dataset; log total chunks created."""
    all_chunks: list[dict[str, Any]] = []
    for verse in verses:
        all_chunks.extend(chunk_verse(verse))
    logger.info(
        "Gita chunking complete: %d verses → %d chunks",
        len(verses),
        len(all_chunks),
    )
    return all_chunks
