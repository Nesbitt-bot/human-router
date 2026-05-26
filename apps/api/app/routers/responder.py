"""Responder API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models import (
    HumanRequest, Assignment, PoolMembership, Answer,
    RequestStatus, AssignmentStatus, Pool
)

router = APIRouter()


@router.get("/feed")
async def get_feed(
    pool_id: int,
    responder_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get available requests for a responder's pool."""
    # Verify membership
    result = await db.execute(
        select(PoolMembership)
        .where(
            PoolMembership.pool_id == pool_id,
            PoolMembership.user_id == responder_id,
        )
    )
    membership = result.scalar_one_or_none()

    if not membership:
        raise HTTPException(status_code=403, detail="Not a member of this pool")

    # Get unclaimed requests
    result = await db.execute(
        select(HumanRequest)
        .where(
            HumanRequest.pool_id == pool_id,
            HumanRequest.status.in_([
                RequestStatus.QUEUED,
                RequestStatus.WAITING_FOR_RESPONDER,
            ]),
        )
        .order_by(HumanRequest.created_at.asc())
        .limit(50)
    )
    requests = result.scalars().all()

    return {
        "pool_id": pool_id,
        "available_requests": [
            {
                "id": r.id,
                "generation": r.generation,
                "prompt_preview": r.prompt_text[:200] + "..." if len(r.prompt_text) > 200 else r.prompt_text,
                "created_at": r.created_at.isoformat(),
                "expires_at": r.expires_at.isoformat() if r.expires_at else None,
            }
            for r in requests
        ],
    }


@router.post("/requests/{request_id}/claim")
async def claim_request(
    request_id: int,
    responder_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Claim a request for answering."""
    from app.services.assignment_service import AssignmentService

    service = AssignmentService(db)

    assignment = await service.claim_request(request_id, responder_id)

    if not assignment:
        # Check why it failed
        result = await db.execute(
            select(HumanRequest).where(HumanRequest.id == request_id)
        )
        request = result.scalar_one_or_none()

        if not request:
            raise HTTPException(status_code=404, detail="Request not found")

        if request.status not in [RequestStatus.QUEUED, RequestStatus.WAITING_FOR_RESPONDER]:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": {
                        "message": f"request is already claimed by another responder",
                        "type": "concurrent_modification_error",
                        "code": "already_claimed",
                    }
                },
            )

        raise HTTPException(status_code=403, detail="Not a member of the request's pool")

    return {
        "request_id": request_id,
        "assignment_id": assignment.id,
        "status": assignment.status.value,
        "expires_at": assignment.expires_at.isoformat() if assignment.expires_at else None,
    }


@router.post("/requests/{request_id}/release")
async def release_request(
    request_id: int,
    responder_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Release a claimed request back to the pool."""
    from app.services.assignment_service import AssignmentService

    service = AssignmentService(db)

    result = await db.execute(
        select(Assignment)
        .where(
            Assignment.request_id == request_id,
            Assignment.responder_id == responder_id,
        )
    )
    assignment = result.scalar_one_or_none()

    if not assignment:
        raise HTTPException(status_code=404, detail="No active assignment found")

    released = await service.release_assignment(assignment.id)

    if not released:
        raise HTTPException(status_code=400, detail="Could not release assignment")

    return {
        "request_id": request_id,
        "status": "released",
    }


@router.post("/requests/{request_id}/answer")
async def submit_answer(
    request_id: int,
    responder_id: int,
    data: dict,
    db: AsyncSession = Depends(get_db),
):
    """Submit an answer for a claimed request."""
    from app.services.answer_service import AnswerService

    content = data.get("content_markdown")
    if not content:
        raise HTTPException(status_code=400, detail="content_markdown is required")

    service = AnswerService(db)

    answer = await service.submit_answer(request_id, responder_id, content)

    if not answer:
        # Get request to determine why
        result = await db.execute(
            select(HumanRequest).where(HumanRequest.id == request_id)
        )
        request = result.scalar_one_or_none()

        if not request:
            raise HTTPException(status_code=404, detail="Request not found")

        if request.status in [RequestStatus.ABORTED, RequestStatus.CANCELLED, RequestStatus.EXPIRED]:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": {
                        "message": f"cannot answer request in status {request.status.value}",
                        "type": "invalid_state_error",
                        "code": "invalid_request_state",
                    }
                },
            )

        raise HTTPException(status_code=403, detail="You do not have an active assignment for this request")

    return {
        "answer_id": answer.id,
        "request_id": request_id,
        "status": answer.status.value,
        "submitted_at": answer.submitted_at.isoformat(),
    }


@router.get("/requests/{request_id}")
async def get_request_detail(
    request_id: int,
    responder_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get details of a request for a responder."""
    result = await db.execute(
        select(HumanRequest)
        .where(HumanRequest.id == request_id)
    )
    request = result.scalar_one_or_none()

    if not request:
        raise HTTPException(status_code=404, detail="Request not found")

    # Check access
    result = await db.execute(
        select(PoolMembership)
        .where(
            PoolMembership.pool_id == request.pool_id,
            PoolMembership.user_id == responder_id,
        )
    )
    membership = result.scalar_one_or_none()

    if not membership:
        raise HTTPException(status_code=403, detail="Not a member of this pool")

    return {
        "id": request.id,
        "generation": request.generation,
        "status": request.status.value,
        "prompt_text": request.prompt_text,
        "created_at": request.created_at.isoformat(),
        "expires_at": request.expires_at.isoformat() if request.expires_at else None,
        "is_aborted": request.status == RequestStatus.ABORTED,
    }


@router.get("/claimed")
async def get_claimed_requests(
    responder_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get all claimed requests for a responder."""
    result = await db.execute(
        select(HumanRequest)
        .join(Assignment)
        .where(
            Assignment.responder_id == responder_id,
            Assignment.status == AssignmentStatus.ACTIVE,
        )
    )
    requests = result.scalars().all()

    return {
        "claimed_requests": [
            {
                "id": r.id,
                "generation": r.generation,
                "status": r.status.value,
                "prompt_preview": r.prompt_text[:200] + "..." if len(r.prompt_text) > 200 else r.prompt_text,
                "assigned_at": r.created_at.isoformat(),
            }
            for r in requests
        ],
    }


@router.post("/presence")
async def update_presence(
    data: dict,
    responder_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Update responder presence status."""
    status = data.get("status")
    if status not in ["online", "idle", "offline"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    from sqlalchemy import update
    from app.models import PoolMembership

    await db.execute(
        update(PoolMembership)
        .where(PoolMembership.user_id == responder_id)
        .values(
            responder_status=status,
            last_seen_at=func.now(),
        )
    )

    return {"status": "ok", "presence": status}
