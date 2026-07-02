"""
Semantic retriever — Pinecone dense search only.

Full chunk text is loaded from S3 using Postgres registry references
(with Pinecone metadata fallback for s3_key).
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

from langsmith import traceable
from pinecone import Pinecone

from api.db.chunk_store import get_chunks_by_ids
from config.settings import (
    PINECONE_API_KEY,
    PINECONE_INDEX_NAME,
    DEFAULT_NAMESPACE,
    TOP_K,
)
from core.embeddings import embed_query
from storage.s3_client import get_chunks_json_batch

logger = logging.getLogger(__name__)

_index = None


def _get_index():
    global _index
    if _index is None:
        _index = Pinecone(api_key=PINECONE_API_KEY).Index(PINECONE_INDEX_NAME)
    return _index


def _db_url() -> str:
    return os.getenv("DATABASE_URL", "").replace(
        "postgresql+asyncpg://", "postgresql://"
    )


async def _acquire_conn():
    import asyncpg

    return await asyncpg.connect(_db_url())


def _run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _pinecone_metadata_for_filter(
    chapter: int | None,
    verse: int | None,
) -> dict | None:
    filt: dict = {}
    if chapter is not None:
        filt["chapter"] = {"$eq": chapter}
    if verse is not None:
        filt["verse"] = {"$eq": verse}
    return filt or None


def _dense_search(
    query: str,
    namespace: str,
    top_k: int,
    chapter: int | None = None,
    verse: int | None = None,
) -> list[dict[str, Any]]:
    q_vec = embed_query(query)
    index = _get_index()
    results = index.query(
        vector=q_vec,
        top_k=top_k,
        include_metadata=True,
        namespace=namespace,
        filter=_pinecone_metadata_for_filter(chapter, verse),
    )
    docs: list[dict[str, Any]] = []
    for match in results.matches:
        meta = dict(match.metadata or {})
        docs.append(
            {
                "chunk_id": match.id,
                "score": round(float(match.score or 0), 4),
                "pinecone_id": match.id,
                **meta,
            }
        )
    return docs


def _registry_row_from_pinecone(hit: dict[str, Any]) -> dict[str, Any]:
    """Build a minimal registry row when Postgres has no entry."""
    meta = {k: v for k, v in hit.items() if k not in ("chunk_id", "score", "pinecone_id")}
    return {
        "chunk_id": hit["chunk_id"],
        "pinecone_id": hit.get("pinecone_id", hit["chunk_id"]),
        "s3_key": hit.get("s3_key", ""),
        "namespace": hit.get("namespace"),
        "scripture": hit.get("scripture"),
        "chapter": hit.get("chapter"),
        "verse": hit.get("verse"),
        "chunk_type": hit.get("chunk_type"),
        "metadata": meta,
        "score": hit.get("score", 0),
    }


def _hydrate_from_s3(registry_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge registry rows with full chunk payloads from S3."""
    s3_keys = [r["s3_key"] for r in registry_rows if r.get("s3_key")]
    payloads = get_chunks_json_batch(s3_keys)

    hydrated: list[dict[str, Any]] = []
    for row in registry_rows:
        s3_key = row.get("s3_key", "")
        payload = payloads.get(s3_key, {})
        meta = row.get("metadata") or payload.get("metadata") or {}
        doc = {
            "chunk_id": row["chunk_id"],
            "score": row.get("score", 0),
            "s3_key": s3_key,
            "namespace": row.get("namespace"),
            "scripture": row.get("scripture"),
            "chapter": row.get("chapter") or meta.get("chapter"),
            "verse": row.get("verse") or meta.get("verse"),
            "chunk_type": row.get("chunk_type") or meta.get("chunk_type"),
            "text": payload.get("text", ""),
        }
        for key, val in meta.items():
            if key not in doc and val is not None:
                doc[key] = val
        hydrated.append(doc)
    return hydrated


async def _semantic_retrieve_async(
    query: str,
    top_k: int,
    namespace: str,
    chapter: int | None,
    verse: int | None,
) -> list[dict[str, Any]]:
    dense_docs = _dense_search(query, namespace, top_k, chapter, verse)
    if not dense_docs:
        return []

    top_ids = [d["chunk_id"] for d in dense_docs]
    scores = {d["chunk_id"]: d["score"] for d in dense_docs}
    pinecone_by_id = {d["chunk_id"]: d for d in dense_docs}

    conn = await _acquire_conn()
    try:
        registry = await get_chunks_by_ids(conn, top_ids)
    finally:
        await conn.close()

    id_to_row = {r["chunk_id"]: r for r in registry}
    ordered_rows: list[dict[str, Any]] = []
    for cid in top_ids:
        row = id_to_row.get(cid)
        if row:
            row = dict(row)
            row["score"] = scores.get(cid, 0)
            ordered_rows.append(row)
        else:
            hit = pinecone_by_id.get(cid)
            if hit and hit.get("s3_key"):
                logger.warning(
                    "Registry miss for chunk_id=%s — using Pinecone s3_key fallback",
                    cid,
                )
                ordered_rows.append(_registry_row_from_pinecone(hit))

    return _hydrate_from_s3(ordered_rows)


@traceable(
    name="semantic_retrieve",
    run_type="retriever",
    metadata={"retriever": "pinecone_semantic"},
)
def retrieve(
    query: str,
    top_k: int = TOP_K,
    namespace: str = DEFAULT_NAMESPACE,
    chapter: int | None = None,
    verse: int | None = None,
) -> list[dict[str, Any]]:
    """
    Pinecone semantic search with Postgres registry lookup and S3 hydration.
    """
    return _run_async(
        _semantic_retrieve_async(query, top_k, namespace, chapter, verse)
    )
