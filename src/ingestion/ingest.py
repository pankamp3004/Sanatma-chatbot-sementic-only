"""
Ingestion pipeline — finalized_data → S3 (chunks) + Postgres (refs) + Pinecone (embeddings).

Architecture (dev → prod by changing .env only):
  • S3 / MinIO     — full chunk JSON payloads
  • PostgreSQL     — chunk_id ↔ s3_key ↔ pinecone_id + structural metadata
  • Pinecone       — embeddings + structural metadata (no passage text)

Usage:
    docker compose up -d
    python -m ingestion.setup_s3
    python -m ingestion.setup_pinecone --recreate
    python -m ingestion.ingest
    python -m ingestion.ingest --scripture bhagavad-gita
    python -m ingestion.ingest --dry-run
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any

from pinecone import Pinecone
from tqdm import tqdm

from api.db.chunk_store import build_s3_key, delete_namespace_chunks, upsert_chunk_registry
from config.constants import (
    EMBED_BATCH_SIZE,
    PINECONE_UPSERT_BATCH,
    SCRIPTURES,
    ScriptureConfig,
)
from config.settings import (
    PINECONE_API_KEY,
    PINECONE_INDEX_NAME,
    validate_ingestion,
)
from core.embeddings import embed_passages
from ingestion.chunkers.gita import chunk_gita_dataset
from ingestion.chunkers.pdf_rag import chunk_pdf_scripture
from storage.s3_client import ensure_bucket_exists, put_chunk_json

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# Pinecone metadata — structural fields only (no embed text / full commentary).
PINECONE_META_KEYS = (
    "scripture",
    "category",
    "sub_category",
    "namespace",
    "chapter",
    "verse",
    "chunk_type",
    "sanskrit_devanagari",
    "sanskrit_iast",
    "part",
    "total_parts",
    "source_file",
    "page_start",
    "page_end",
    "s3_key",
)


def _db_url() -> str:
    from config.settings import DATABASE_URL

    return DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")


def _load_gita_verses(path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "chunks" in data:
        return data["chunks"]
    if isinstance(data, list):
        return data
    raise ValueError(f"Unexpected Gita JSON structure in {path}")


def _build_chunks_for_scripture(cfg: ScriptureConfig) -> list[dict[str, Any]]:
    if cfg.source_type == "json":
        verses = _load_gita_verses(cfg.source_path)
        return chunk_gita_dataset(verses)
    return chunk_pdf_scripture(cfg)


def _pinecone_vector(chunk: dict[str, Any], vector: list[float], s3_key: str) -> dict:
    meta = {k: chunk["metadata"][k] for k in PINECONE_META_KEYS if k in chunk["metadata"]}
    meta["s3_key"] = s3_key
    # Trim long sanskrit for Pinecone metadata size limits
    for key in ("sanskrit_devanagari", "sanskrit_iast"):
        if key in meta and isinstance(meta[key], str) and len(meta[key]) > 2000:
            meta[key] = meta[key][:2000]
    return {"id": chunk["chunk_id"], "values": vector, "metadata": meta}


async def _ingest_scripture(
    cfg: ScriptureConfig,
    pc_index,
    conn,
) -> int:
    chunks = _build_chunks_for_scripture(cfg)
    ids = [c["chunk_id"] for c in chunks]
    if len(ids) != len(set(ids)):
        dupes = {x for x in ids if ids.count(x) > 1}
        raise ValueError(f"Duplicate chunk_ids in {cfg.slug}: {dupes}")

    logger.info(
        "[%s] %d chunks ready for upload (namespace=%s)",
        cfg.slug,
        len(chunks),
        cfg.namespace,
    )

    deleted = await delete_namespace_chunks(conn, cfg.namespace)
    if deleted:
        logger.info("[%s] Cleared %d existing registry rows", cfg.slug, deleted)
    try:
        pc_index.delete(namespace=cfg.namespace, delete_all=True)
        logger.info("[%s] Cleared Pinecone namespace vectors", cfg.slug)
    except Exception as exc:
        logger.warning("[%s] Pinecone namespace delete skipped: %s", cfg.slug, exc)

    total = 0
    pinecone_batch: list[dict] = []

    for i in tqdm(
        range(0, len(chunks), EMBED_BATCH_SIZE),
        desc=f"Ingest {cfg.slug}",
    ):
        batch = chunks[i : i + EMBED_BATCH_SIZE]
        texts = [c["text"] for c in batch]
        vectors = embed_passages(texts)

        for chunk, vec in zip(batch, vectors):
            s3_key = build_s3_key(cfg.namespace, chunk["chunk_id"])
            payload = {
                "chunk_id": chunk["chunk_id"],
                "text": chunk["text"],
                "metadata": chunk["metadata"],
            }

            put_chunk_json(s3_key, payload)
            meta = chunk["metadata"]
            await upsert_chunk_registry(
                conn,
                chunk_id=chunk["chunk_id"],
                pinecone_id=chunk["chunk_id"],
                s3_key=s3_key,
                namespace=cfg.namespace,
                scripture=meta.get("scripture", cfg.slug),
                metadata=meta,
                category=meta.get("category"),
                sub_category=meta.get("sub_category"),
                chapter=meta.get("chapter"),
                verse=meta.get("verse"),
                chunk_type=meta.get("chunk_type"),
            )
            pinecone_batch.append(_pinecone_vector(chunk, vec, s3_key))

        while len(pinecone_batch) >= PINECONE_UPSERT_BATCH:
            to_send = pinecone_batch[:PINECONE_UPSERT_BATCH]
            pinecone_batch = pinecone_batch[PINECONE_UPSERT_BATCH:]
            pc_index.upsert(vectors=to_send, namespace=cfg.namespace)
            total += len(to_send)
            time.sleep(0.05)

    if pinecone_batch:
        pc_index.upsert(vectors=pinecone_batch, namespace=cfg.namespace)
        total += len(pinecone_batch)

    logger.info("[%s] Upserted %d vectors to Pinecone", cfg.slug, total)
    return total


async def _run_async(
    scriptures: list[str] | None,
    dry_run: bool,
) -> None:
    validate_ingestion(require_storage=not dry_run)
    import asyncpg

    targets = scriptures or list(SCRIPTURES.keys())
    for slug in targets:
        if slug not in SCRIPTURES:
            raise ValueError(f"Unknown scripture: {slug}. Choose from {list(SCRIPTURES)}")

    if not dry_run:
        ensure_bucket_exists()

    grand_total = 0
    if dry_run:
        for slug in targets:
            cfg = SCRIPTURES[slug]
            chunks = _build_chunks_for_scripture(cfg)
            logger.info(
                "[%s] %d chunks ready (namespace=%s)",
                cfg.slug,
                len(chunks),
                cfg.namespace,
            )
            if chunks:
                logger.info("[dry-run] sample chunk_id=%s", chunks[0]["chunk_id"])
            grand_total += len(chunks)
        logger.info("Dry-run complete — %d total chunks, no data uploaded.", grand_total)
        return

    pc_index = Pinecone(api_key=PINECONE_API_KEY).Index(PINECONE_INDEX_NAME)
    conn = await asyncpg.connect(_db_url())

    # Ensure chunks table exists
    init_sql_path = Path(__file__).resolve().parents[1] / "api" / "db" / "init.sql"
    with open(init_sql_path, encoding="utf-8") as f:
        await conn.execute(f.read())

    try:
        for slug in targets:
            cfg = SCRIPTURES[slug]
            grand_total += await _ingest_scripture(cfg, pc_index, conn)
    finally:
        await conn.close()

    stats = pc_index.describe_index_stats()
    logger.info("Ingestion complete. Total vectors upserted: %d", grand_total)
    logger.info("Pinecone index stats: %s", stats)


def run(scriptures: list[str] | None = None, dry_run: bool = False) -> None:
    asyncio.run(_run_async(scriptures, dry_run))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest finalized_data into S3/PG/Pinecone")
    parser.add_argument("--dry-run", action="store_true", help="Validate chunking only")
    parser.add_argument(
        "--scripture",
        action="append",
        dest="scriptures",
        help="Ingest one scripture slug (repeatable). Default: all five.",
    )
    args = parser.parse_args()
    run(scriptures=args.scriptures, dry_run=args.dry_run)
