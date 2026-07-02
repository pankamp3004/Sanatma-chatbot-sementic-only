"""
Sanatma FastAPI backend.

Run (from repo root):
    uv run uvicorn api.main:app --reload --port 8000
"""

import sys
import os
from pathlib import Path

_SRC_ROOT = Path(__file__).resolve().parent.parent
_REPO_ROOT = _SRC_ROOT.parent
if str(_SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(_SRC_ROOT))

from dotenv import load_dotenv

load_dotenv(_REPO_ROOT / ".env")

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.db.connection import init_db_pool, close_db_pool, get_pool
from api.routes.chat import router as chat_router
from api.routes.history import router as history_router

_INIT_SQL = Path(__file__).resolve().parent / "db" / "init.sql"


async def _run_schema() -> None:
    """Execute init.sql idempotently to create tables if they don't exist."""
    pool = get_pool()
    if pool is None:
        return
    sql = _INIT_SQL.read_text(encoding="utf-8")
    async with pool.acquire() as conn:
        await conn.execute(sql)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    await init_db_pool()
    await _run_schema()
    from core.embeddings import get_embedding_model
    get_embedding_model()
    yield
    await close_db_pool()


app = FastAPI(
    title="Sanatma API",
    description="RAG chatbot for Indian scriptures",
    version="1.0.0",
    lifespan=lifespan,
)

_ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000",
).split(",")
_origin_regex = os.getenv(
    "ALLOWED_ORIGIN_REGEX",
    r"^https?://192\.168\.\d{1,3}\.\d{1,3}(:\d+)?$",
).strip()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _ALLOWED_ORIGINS if o.strip()],
    allow_origin_regex=_origin_regex or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router, prefix="/api/chat", tags=["chat"])
app.include_router(history_router, prefix="/api/conversations", tags=["conversations"])


@app.get("/health")
async def health():
    return {"status": "ok"}
