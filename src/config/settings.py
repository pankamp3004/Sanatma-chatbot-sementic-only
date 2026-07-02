import os

from dotenv import load_dotenv

from config.constants import DEFAULT_NAMESPACE, PINECONE_NAMESPACES
from config.paths import REPO_ROOT

# Load .env from repo root (works even if cwd is not the project folder).
load_dotenv(REPO_ROOT / ".env")

# Hugging Face Hub — used by sentence-transformers when resolving / downloading models.
# Either name works; we normalize so huggingface_hub always sees a token.
_hf = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_HUB_TOKEN")
if _hf:
    os.environ["HF_TOKEN"] = _hf.strip()
    os.environ["HUGGINGFACE_HUB_TOKEN"] = _hf.strip()

# ── Pinecone ──────────────────────────────────────────────────────────────
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "sanatma")
PINECONE_CLOUD = os.getenv("PINECONE_CLOUD", "aws")
PINECONE_REGION = os.getenv("PINECONE_REGION", "us-east-1")

# ── Cerebras LLM ─────────────────────────────────────────────────────────
CEREBRAS_API_KEY = os.getenv("CEREBRAS_API_KEY")
# Public Cerebras inference IDs — see https://inference-docs.cerebras.ai/models
# Production: llama3.1-8b, gpt-oss-120b (not "llama-3.3-70b"; that id is not on Cerebras Cloud).
CEREBRAS_MODEL = os.getenv("CEREBRAS_MODEL", "llama3.1-8b")
# API output ceiling — brevity comes from prompts, not a tight cut-off.
CEREBRAS_MAX_TOKENS = int(os.getenv("CEREBRAS_MAX_TOKENS", "2048"))

# ── Embeddings (intfloat/multilingual-e5-small) ───────────────────────────
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "384"))
# E5 models require query/passage prefixes — see core/embeddings.py
E5_QUERY_PREFIX = os.getenv("E5_QUERY_PREFIX", "query: ")
E5_PASSAGE_PREFIX = os.getenv("E5_PASSAGE_PREFIX", "passage: ")

# ── S3 / object storage (MinIO locally, AWS S3 in production) ─────────────
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "sanatma-chunks")
S3_REGION = os.getenv("AWS_REGION", os.getenv("S3_REGION", "us-east-1"))
S3_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", os.getenv("S3_ACCESS_KEY_ID", ""))
S3_SECRET_ACCESS_KEY = os.getenv(
    "AWS_SECRET_ACCESS_KEY", os.getenv("S3_SECRET_ACCESS_KEY", "")
)
# Set for MinIO / local S3-compatible storage; leave empty for real AWS S3.
S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "").strip() or None

# ── PostgreSQL ────────────────────────────────────────────────────────────
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/sanatma",
)

# ── Retrieval ─────────────────────────────────────────────────────────────
TOP_K = int(os.getenv("TOP_K", "7"))

# ── Namespaces (one per scripture in finalized_data) ──────────────────────
DEFAULT_NAMESPACE = os.getenv("DEFAULT_NAMESPACE", DEFAULT_NAMESPACE)
PINECONE_READY_NAMESPACES = frozenset(
    ns.strip()
    for ns in os.getenv(
        "PINECONE_READY_NAMESPACES",
        ",".join(sorted(PINECONE_NAMESPACES)),
    ).split(",")
    if ns.strip()
)

def validate_ingestion(*, require_storage: bool = True):
    """Validate env vars required for ingestion."""
    checks = [("PINECONE_API_KEY", PINECONE_API_KEY)]
    if require_storage:
        checks.extend([
            ("AWS_ACCESS_KEY_ID / S3_ACCESS_KEY_ID", S3_ACCESS_KEY_ID),
            ("AWS_SECRET_ACCESS_KEY / S3_SECRET_ACCESS_KEY", S3_SECRET_ACCESS_KEY),
            ("DATABASE_URL", DATABASE_URL),
        ])
    missing = [name for name, val in checks if not val]
    if missing:
        raise EnvironmentError(f"Missing env vars: {', '.join(missing)}")


def validate_runtime():
    """Validate env vars required for the chatbot runtime."""
    missing = [
        name
        for name, val in [
            ("PINECONE_API_KEY", PINECONE_API_KEY),
            ("CEREBRAS_API_KEY", CEREBRAS_API_KEY),
        ]
        if not val
    ]
    if missing:
        raise EnvironmentError(f"Missing env vars: {', '.join(missing)}")
