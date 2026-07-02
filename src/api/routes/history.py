"""
Conversation history CRUD endpoints.

GET    /api/conversations?session_id=        — list conversations for session
POST   /api/conversations                    — create new conversation
GET    /api/conversations/{id}/messages      — messages for a conversation
DELETE /api/conversations/{id}?session_id=   — delete conversation
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from api.schemas import ConversationCreate, ConversationOut, MessageOut
from api.db.connection import get_db
from api.db.models import (
    create_conversation,
    get_conversations,
    get_conversation,
    get_messages,
    delete_conversation,
)

router = APIRouter()


@router.get("", response_model=list[ConversationOut])
async def list_conversations(
    session_id: str = Query(..., description="Browser session UUID"),
    conn=Depends(get_db),
):
    rows = await get_conversations(conn, session_id)
    return rows


@router.post("", response_model=ConversationOut, status_code=201)
async def new_conversation(body: ConversationCreate, conn=Depends(get_db)):
    row = await create_conversation(conn, body.session_id, body.language)
    return row


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
async def list_messages(conversation_id: UUID, conn=Depends(get_db)):
    convo = await get_conversation(conn, conversation_id)
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    rows = await get_messages(conn, conversation_id)
    return rows


@router.delete("/{conversation_id}", status_code=204)
async def remove_conversation(
    conversation_id: UUID,
    session_id: str = Query(...),
    conn=Depends(get_db),
):
    deleted = await delete_conversation(conn, conversation_id, session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
