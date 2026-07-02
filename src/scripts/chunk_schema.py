"""Canonical chunk field helpers — supports legacy alias keys from older datasets."""

from __future__ import annotations

_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "sanskrit_devanagari": ("sanskrit",),
    "sanskrit_iast": ("transliteration", "iast"),
    "hindi_commentary": ("commentary_hi",),
    "english_commentary": ("commentary_en",),
    "hindi": ("text_hi",),
    "english": ("text_en",),
}


def get_text_field(doc: dict, field: str) -> str:
    """Return a text field, checking canonical name then known aliases."""
    val = doc.get(field)
    if val:
        return str(val)
    for alias in _FIELD_ALIASES.get(field, ()):
        val = doc.get(alias)
        if val:
            return str(val)
    return ""
