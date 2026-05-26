"""OpenAI-compatible API routes."""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models import HumanRequest, Message, RequestStatus, MessageType
from app.services.openai_compat_service import OpenAICompatService

router = APIRouter()


@router.get("/human-requests/{request_id}")
async def get_human_request(
    request_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get detailed status of a human request."""
    result = await db.execute(
        select(HumanRequest)
        .where(HumanRequest.id == request_id)
    )
    request = result.scalar_one_or_none()

    if not request:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "message": f"request {request_id} not found",
                    "type": "not_found_error",
                    "code": "request_not_found",
                }
            },
        )

    # Get latest message
    result = await db.execute(
        select(Message)
        .where(Message.request_id == request_id)
        .order_by(Message.created_at.desc())
        .limit(1)
    )
    latest_message = result.scalar_one_or_none()

    return {
        "request_id": str(request.id),
        "conversation_id": request.conversation_id,
        "sender_id": request.sender_id,
        "pool_id": request.pool_id,
        "generation": request.generation,
        "status": request.status.value,
        "prompt_text": request.prompt_text,
        "placeholder_count": request.placeholder_count,
        "created_at": request.created_at.isoformat(),
        "updated_at": request.updated_at.isoformat(),
        "expires_at": request.expires_at.isoformat() if request.expires_at else None,
        "answered_at": request.answered_at.isoformat() if request.answered_at else None,
        "delivered_at": request.delivered_at.isoformat() if request.delivered_at else None,
        "latest_message": {
            "role": latest_message.role if latest_message else None,
            "content": latest_message.content if latest_message else None,
            "type": latest_message.message_type.value if latest_message else None,
            "created_at": latest_message.created_at.isoformat() if latest_message else None,
        } if latest_message else None,
    }


@router.get("/human-requests/{request_id}/openai")
async def get_human_request_openai(
    request_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get OpenAI-shaped response for a human request."""
    result = await db.execute(
        select(HumanRequest)
        .where(HumanRequest.id == request_id)
    )
    request = result.scalar_one_or_none()

    if not request:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "message": f"request {request_id} not found",
                    "type": "not_found_error",
                    "code": "request_not_found",
                }
            },
        )

    service = OpenAICompatService(db)
    return service.build_openai_response(request)


@router.post("/human-requests/{request_id}/cancel")
async def cancel_human_request(
    request_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Cancel a pending human request."""
    from app.services.request_service import RequestService

    service = RequestService(db)

    try:
        # TODO: Add sender_id from auth
        request = await service.cancel_request(request_id, sender_id=1)

        if not request:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "message": f"request {request_id} not found or cannot be cancelled",
                        "type": "invalid_request_error",
                        "code": "cannot_cancel",
                    }
                },
            )

        return {
            "request_id": str(request.id),
            "status": request.status.value,
            "cancelled_at": request.cancelled_at.isoformat(),
        }
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": str(e),
                    "type": "invalid_request_error",
                    "code": "invalid_state",
                }
            },
        )
