"""
PostgreSQL async connection pool using asyncpg.

Usage in FastAPI:
    from api.db.connection import get_db, init_db_pool, close_db_pool
"""

from __future__ import annotations

import os
import asyncpg
from asyncpg import Pool

_pool: Pool | None = None


async def init_db_pool() -> None:
    """Create the connection pool. Called once at FastAPI startup."""
    global _pool
    database_url = os.getenv("DATABASE_URL", "")
    # asyncpg uses postgresql:// not postgresql+asyncpg://
    url = database_url.replace("postgresql+asyncpg://", "postgresql://")
    _pool = await asyncpg.create_pool(url, min_size=2, max_size=10)


async def close_db_pool() -> None:
    """Close the connection pool. Called at FastAPI shutdown."""
    global _pool
    if _pool:
        await _pool.close()
        _pool = None


def get_pool() -> Pool | None:
    """Return the pool instance (used by startup schema runner)."""
    return _pool


async def get_db() -> asyncpg.Connection:
    """FastAPI dependency — yields a connection from the pool."""
    if _pool is None:
        raise RuntimeError("DB pool not initialized. Call init_db_pool() first.")
    async with _pool.acquire() as conn:
        yield conn
