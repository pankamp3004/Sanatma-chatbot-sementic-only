"""
Database helper functions (raw asyncpg — no ORM overhead).

All queries use parameterised statements to prevent SQL injection.
"""

from __future__ import annotations

import json
from uuid import UUID
from typing import Any

import asyncpg

# ── Conversations ─────────────────────────────────────────────────────────

async def create_conversation(
    conn: asyncpg.Connection,
    session_id: str,
    language: str = "en",
    title: str | None = None,
) -> dict[str, Any]:
    row = await conn.fetchrow(
        """
        INSERT INTO conversations (session_id, language, title)
        VALUES ($1, $2, $3)
        RETURNING id, session_id, title, language,
                  created_at::text, updated_at::text
        """,
        session_id, language, title,
    )
    return dict(row)


async def get_conversations(
    conn: asyncpg.Connection,
    session_id: str,
) -> list[dict[str, Any]]:
    rows = await conn.fetch(
        """
        SELECT id, session_id, title, language,
               created_at::text, updated_at::text
        FROM conversations
        WHERE session_id = $1
        ORDER BY updated_at DESC
        LIMIT 100
        """,
        session_id,
    )
    return [dict(r) for r in rows]


async def get_conversation(
    conn: asyncpg.Connection,
    conversation_id: UUID,
) -> dict[str, Any] | None:
    row = await conn.fetchrow(
        """
        SELECT id, session_id, title, language,
               created_at::text, updated_at::text
        FROM conversations WHERE id = $1
        """,
        conversation_id,
    )
    return dict(row) if row else None


async def set_conversation_title(
    conn: asyncpg.Connection,
    conversation_id: UUID,
    title: str,
) -> None:
    await conn.execute(
        "UPDATE conversations SET title = $1 WHERE id = $2 AND title IS NULL",
        title[:500], conversation_id,
    )


async def delete_conversation(
    conn: asyncpg.Connection,
    conversation_id: UUID,
    session_id: str,
) -> bool:
    result = await conn.execute(
        "DELETE FROM conversations WHERE id = $1 AND session_id = $2",
        conversation_id, session_id,
    )
    return result == "DELETE 1"


# ── Messages ──────────────────────────────────────────────────────────────

async def save_message(
    conn: asyncpg.Connection,
    conversation_id: UUID,
    role: str,
    content: str,
    sources: list[dict] | None = None,
    intent: str | None = None,
    search_query: str | None = None,
) -> dict[str, Any]:
    row = await conn.fetchrow(
        """
        INSERT INTO messages
            (conversation_id, role, content, sources, intent, search_query)
        VALUES ($1, $2, $3, $4::jsonb, $5, $6)
        RETURNING id, conversation_id, role, content,
                  sources::text, intent, search_query, created_at::text
        """,
        conversation_id,
        role,
        content,
        json.dumps(sources or []),
        intent,
        search_query,
    )
    result = dict(row)
    # Parse sources back from JSON string
    result["sources"] = json.loads(result["sources"])
    return result


async def get_messages(
    conn: asyncpg.Connection,
    conversation_id: UUID,
) -> list[dict[str, Any]]:
    rows = await conn.fetch(
        """
        SELECT id, conversation_id, role, content,
               sources::text, intent, search_query, created_at::text
        FROM messages
        WHERE conversation_id = $1
        ORDER BY created_at ASC
        """,
        conversation_id,
    )
    results = []
    for r in rows:
        d = dict(r)
        d["sources"] = json.loads(d["sources"])
        results.append(d)
    return results
