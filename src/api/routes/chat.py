"""
POST /api/chat/stream — Server-Sent Events streaming endpoint.

Root-cause note: FastAPI's Depends(get_db) releases the connection back to
the pool the moment the route function returns. For a StreamingResponse the
body generator runs *after* that return, so using the injected `conn` inside
event_generator() causes:
    InterfaceError: cannot call Connection.fetchrow(): connection has been
    released back to the pool.

Fix: acquire connections directly from the pool —
  * one short-lived connection for the pre-stream DB writes (create
    conversation + save user message), closed before streaming starts.
  * one short-lived connection for the post-stream assistant-message save,
    acquired fresh inside event_generator().
"""

from __future__ import annotations

import json
import asyncio
import math
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from api.schemas import ChatRequest
from api.db.connection import get_pool
from api.db.models import (
    create_conversation,
    get_conversation,
    save_message,
    set_conversation_title,
)
from retrieval.graph import ask_stream

router = APIRouter()

_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix="rag-worker")
_SENTINEL = object()


def _safe_json(obj: object) -> str:
    """JSON serializer that converts NaN/Inf floats to null."""
    def default(o: object) -> object:
        if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
            return None
        raise TypeError(f"Object of type {type(o)} is not JSON serializable")
    return json.dumps(obj, default=default)


@router.post("/stream")
async def chat_stream(req: ChatRequest):
    pool = get_pool()
    if pool is None:
        raise HTTPException(status_code=503, detail="Database not available")

    # ── Pre-stream DB work (connection fully closed before streaming starts) ──
    async with pool.acquire() as conn:
        if req.conversation_id:
            convo = await get_conversation(conn, req.conversation_id)
            if not convo:
                raise HTTPException(status_code=404, detail="Conversation not found")
            conversation_id: UUID = req.conversation_id
        else:
            convo = await create_conversation(conn, req.session_id, req.language)
            conversation_id = convo["id"]

        await save_message(conn, conversation_id, "user", req.query)
        await set_conversation_title(conn, conversation_id, req.query[:120])

    history = [{"role": m.role, "content": m.content} for m in req.chat_history]

    async def event_generator():
        full_response = ""
        sources: list[dict] = []
        intent: str | None = None
        search_query: str | None = None

        queue: asyncio.Queue = asyncio.Queue()
        loop = asyncio.get_event_loop()

        def _run_stream_in_thread() -> None:
            try:
                for event in ask_stream(
                    query=req.query,
                    language=req.language,
                    chat_history=history,
                    cerebras_api_key=req.cerebras_api_key,
                ):
                    loop.call_soon_threadsafe(queue.put_nowait, event)
            except Exception as exc:
                err = {"type": "error", "message": str(exc)}
                loop.call_soon_threadsafe(queue.put_nowait, err)
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, _SENTINEL)

        loop.run_in_executor(_EXECUTOR, _run_stream_in_thread)

        while True:
            event = await queue.get()
            if event is _SENTINEL:
                break

            etype = event.get("type")
            if etype == "token":
                full_response += event.get("content", "")
            elif etype == "sources":
                sources = event.get("sources", [])
            elif etype == "intent":
                intent = event.get("intent")
                search_query = event.get("search_query")

            yield f"data: {_safe_json(event)}\n\n"

        # Tell the client the stream is complete before DB write (faster UI finalize)
        done_event = {
            "type": "done",
            "conversation_id": str(conversation_id),
            "message_id": "",
            "sources": sources,
        }
        yield f"data: {_safe_json(done_event)}\n\n"

        # Persist assistant message (does not block the client after done)
        try:
            async with pool.acquire() as conn:
                await save_message(
                    conn,
                    conversation_id,
                    "assistant",
                    full_response,
                    sources,
                    intent,
                    search_query,
                )
        except Exception:
            pass

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
