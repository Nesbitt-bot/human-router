"""Sender API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models import Conversation, Message, TokenLedger, User
from app.models import RequestStatus

router = APIRouter()


@router.get("/conversations")
async def list_conversations(
    sender_id: int,
    db: AsyncSession = Depends(get_db),
):
    """List all conversations for a sender."""
    result = await db.execute(
        select(Conversation)
        .where(Conversation.sender_id == sender_id)
        .order_by(Conversation.created_at.desc())
    )
    conversations = result.scalars().all()

    return {
        "conversations": [
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
                "active_generation": c.active_generation,
            }
            for c in conversations
        ]
    }


@router.post("/conversations")
async def create_conversation(
    data: dict,
    sender_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Create a new conversation."""
    conversation = Conversation(
        sender_id=sender_id,
        title=data.get("title", "New Conversation"),
    )
    db.add(conversation)
    await db.flush()

    return {
        "id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at.isoformat(),
    }


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: int,
    sender_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get a conversation with its messages."""
    result = await db.execute(
        select(Conversation)
        .where(Conversation.id == conversation_id, Conversation.sender_id == sender_id)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    messages = result.scalars().all()

    return {
        "id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at.isoformat(),
        "updated_at": conversation.updated_at.isoformat(),
        "active_generation": conversation.active_generation,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "type": m.message_type.value,
                "created_at": m.created_at.isoformat(),
            }
            for m in messages
        ],
    }


@router.get("/token-usage")
async def get_token_usage(
    sender_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get token usage summary for a sender."""
    result = await db.execute(
        select(TokenLedger)
        .where(TokenLedger.user_id == sender_id)
    )
    entries = result.scalars().all()

    total_tokens = sum(e.estimated_tokens for e in entries)
    total_cost = sum(e.total_cost_micros or 0 for e in entries)

    return {
        "total_estimated_tokens": total_tokens,
        "total_cost_micros": total_cost,
        "by_category": {},
        "entries": [
            {
                "category": e.category.value,
                "estimated_tokens": e.estimated_tokens,
                "total_cost_micros": e.total_cost_micros,
                "created_at": e.created_at.isoformat(),
            }
            for e in entries
        ],
    }
