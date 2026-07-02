"""Pydantic schemas for FastAPI request/response validation."""

from __future__ import annotations

from uuid import UUID
from typing import Any

from pydantic import BaseModel, Field


# ── Chat ──────────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str           # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    query: str
    conversation_id: UUID | None = None
    language: str = Field(default="en", pattern="^(en|hi)$")
    session_id: str
    chat_history: list[ChatMessage] = []
    cerebras_api_key: str | None = None


# ── Conversations ─────────────────────────────────────────────────────────

class ConversationOut(BaseModel):
    id: UUID
    session_id: str
    title: str | None
    language: str
    created_at: str
    updated_at: str


class ConversationCreate(BaseModel):
    session_id: str
    language: str = "en"


# ── Messages ──────────────────────────────────────────────────────────────

class Source(BaseModel):
    chunk_id: str
    chapter: int | None = None
    verse: int | None = None
    score: float


class MessageOut(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    sources: list[dict[str, Any]]
    intent: str | None
    search_query: str | None
    created_at: str
