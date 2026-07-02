"""
Central scripture / namespace / path constants.

Swap S3 bucket + AWS credentials in .env for production — no code changes needed.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from config.paths import REPO_ROOT

FINALIZED_DATA_DIR = REPO_ROOT / "finalized_data"

# Single Pinecone index; one namespace per scripture (5 total).
PINECONE_INDEX_METRIC = "cosine"


class ScriptureSlug(str, Enum):
    BHAGAVAD_GITA = "bhagavad-gita"
    VEDAS = "vedas"
    UPANISHADS = "upnishads"
    PURANAS = "puranas"
    AYURVEDA = "ayurveda"


@dataclass(frozen=True)
class ScriptureConfig:
    slug: str
    namespace: str
    display_name: str
    category: str
    sub_category: str
    source_type: str  # "json" | "pdf"
    source_path: Path


SCRIPTURES: dict[str, ScriptureConfig] = {
    ScriptureSlug.BHAGAVAD_GITA.value: ScriptureConfig(
        slug=ScriptureSlug.BHAGAVAD_GITA.value,
        namespace=ScriptureSlug.BHAGAVAD_GITA.value,
        display_name="Bhagavad Gita",
        category="smriti",
        sub_category="gita",
        source_type="json",
        source_path=FINALIZED_DATA_DIR / "bhagavad_gita" / "bhagavad_gita_complete.json",
    ),
    ScriptureSlug.VEDAS.value: ScriptureConfig(
        slug=ScriptureSlug.VEDAS.value,
        namespace=ScriptureSlug.VEDAS.value,
        display_name="Vedas",
        category="shruti",
        sub_category="vedas",
        source_type="pdf",
        source_path=FINALIZED_DATA_DIR / "Vedas" / "Four-Vedas-English-Translation.pdf",
    ),
    ScriptureSlug.UPANISHADS.value: ScriptureConfig(
        slug=ScriptureSlug.UPANISHADS.value,
        namespace=ScriptureSlug.UPANISHADS.value,
        display_name="Upanishads",
        category="shruti",
        sub_category="upanishads",
        source_type="pdf",
        source_path=FINALIZED_DATA_DIR
        / "Upnishads"
        / "108upanishads_english_translation.pdf",
    ),
    ScriptureSlug.PURANAS.value: ScriptureConfig(
        slug=ScriptureSlug.PURANAS.value,
        namespace=ScriptureSlug.PURANAS.value,
        display_name="Puranas",
        category="smriti",
        sub_category="puranas",
        source_type="pdf",
        source_path=FINALIZED_DATA_DIR
        / "Puranas"
        / "18Puranas_english_translation.pdf",
    ),
    ScriptureSlug.AYURVEDA.value: ScriptureConfig(
        slug=ScriptureSlug.AYURVEDA.value,
        namespace=ScriptureSlug.AYURVEDA.value,
        display_name="Ayurveda",
        category="ayurveda",
        sub_category="charaka",
        source_type="pdf",
        source_path=FINALIZED_DATA_DIR
        / "Ayurveda"
        / "charaka samhita english translation.pdf",
    ),
}

PINECONE_NAMESPACES: frozenset[str] = frozenset(
    cfg.namespace for cfg in SCRIPTURES.values()
)

DEFAULT_NAMESPACE = ScriptureSlug.BHAGAVAD_GITA.value

# Chunking (shared defaults)
MAX_CHUNK_TOKENS = 500
OVERLAP_TOKENS = 50
# OpenAI GPT-4o tokenizer (tiktokenizer.com). cl100k_base over-counts Devanagari.
TIKTOKEN_ENCODING = "o200k_base"
EMBED_BATCH_SIZE = 64
PINECONE_UPSERT_BATCH = 50

# S3 key prefix per namespace — e.g. chunks/bhagavad-gita/BG-2-17-verse.json
S3_CHUNKS_PREFIX = "chunks"
