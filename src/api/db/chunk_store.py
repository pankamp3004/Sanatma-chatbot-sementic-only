"""
Chunk registry helpers — Postgres stores S3 + Pinecone references and structural metadata.
Passage text lives in S3 only.
"""

from __future__ import annotations

import json
import os
from typing import Any

import asyncpg

from config.constants import S3_CHUNKS_PREFIX


def _db_url() -> str:
    url = os.getenv("DATABASE_URL", "")
    return url.replace("postgresql+asyncpg://", "postgresql://")


def build_s3_key(namespace: str, chunk_id: str) -> str:
    return f"{S3_CHUNKS_PREFIX}/{namespace}/{chunk_id}.json"


async def upsert_chunk_registry(
    conn: asyncpg.Connection,
    *,
    chunk_id: str,
    pinecone_id: str,
    s3_key: str,
    namespace: str,
    scripture: str,
    metadata: dict[str, Any],
    category: str | None = None,
    sub_category: str | None = None,
    chapter: int | None = None,
    verse: int | None = None,
    chunk_type: str | None = None,
) -> None:
    await conn.execute(
        """
        INSERT INTO chunks (
            chunk_id, pinecone_id, s3_key, namespace, scripture,
            category, sub_category, chapter, verse, chunk_type,
            metadata
        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11::jsonb)
        ON CONFLICT (chunk_id) DO UPDATE SET
            pinecone_id = EXCLUDED.pinecone_id,
            s3_key = EXCLUDED.s3_key,
            namespace = EXCLUDED.namespace,
            scripture = EXCLUDED.scripture,
            category = EXCLUDED.category,
            sub_category = EXCLUDED.sub_category,
            chapter = EXCLUDED.chapter,
            verse = EXCLUDED.verse,
            chunk_type = EXCLUDED.chunk_type,
            metadata = EXCLUDED.metadata
        """,
        chunk_id,
        pinecone_id,
        s3_key,
        namespace,
        scripture,
        category,
        sub_category,
        chapter,
        verse,
        chunk_type,
        json.dumps(metadata),
    )


async def get_chunks_by_ids(
    conn: asyncpg.Connection,
    chunk_ids: list[str],
) -> list[dict[str, Any]]:
    if not chunk_ids:
        return []
    rows = await conn.fetch(
        """
        SELECT chunk_id, pinecone_id, s3_key, namespace, scripture,
               category, sub_category, chapter, verse, chunk_type,
               metadata::text
        FROM chunks
        WHERE chunk_id = ANY($1::text[])
        """,
        chunk_ids,
    )
    out: list[dict[str, Any]] = []
    for row in rows:
        d = dict(row)
        d["metadata"] = json.loads(d.pop("metadata"))
        out.append(d)
    return out


async def delete_namespace_chunks(
    conn: asyncpg.Connection,
    namespace: str,
) -> int:
    result = await conn.execute(
        "DELETE FROM chunks WHERE namespace = $1",
        namespace,
    )
    # asyncpg returns 'DELETE N'
    try:
        return int(result.split()[-1])
    except (ValueError, IndexError):
        return 0
