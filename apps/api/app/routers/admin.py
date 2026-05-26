"""Admin API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models import (
    User, Pool, PoolMembership, HumanRequest, TokenLedger,
    RequestStatus, UserRole
)

router = APIRouter()


@router.get("/pools")
async def list_pools(db: AsyncSession = Depends(get_db)):
    """List all pools (admin only)."""
    result = await db.execute(select(Pool))
    pools = result.scalars().all()

    return {
        "pools": [
            {
                "id": p.id,
                "slug": p.slug,
                "name": p.name,
                "description": p.description,
                "visibility": p.visibility,
                "mode": p.mode,
                "created_at": p.created_at.isoformat(),
            }
            for p in pools
        ]
    }


@router.post("/pools")
async def create_pool(
    data: dict,
    creator_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Create a new pool (admin only)."""
    pool = Pool(
        slug=data["slug"],
        name=data["name"],
        description=data.get("description"),
        visibility=data.get("visibility", "public"),
        mode=data.get("mode", "claim_then_answer"),
        created_by=creator_id,
    )
    db.add(pool)
    await db.flush()

    # Add creator as owner
    membership = PoolMembership(
        pool_id=pool.id,
        user_id=creator_id,
        role="owner",
    )
    db.add(membership)

    return {
        "id": pool.id,
        "slug": pool.slug,
        "name": pool.name,
    }


@router.get("/requests")
async def list_requests(
    status_filter: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List requests with optional status filter (admin only)."""
    query = select(HumanRequest)

    if status_filter:
        query = query.where(HumanRequest.status == status_filter)

    query = query.order_by(HumanRequest.created_at.desc()).limit(100)

    result = await db.execute(query)
    requests = result.scalars().all()

    return {
        "requests": [
            {
                "id": r.id,
                "conversation_id": r.conversation_id,
                "sender_id": r.sender_id,
                "pool_id": r.pool_id,
                "status": r.status.value,
                "created_at": r.created_at.isoformat(),
                "updated_at": r.updated_at.isoformat(),
            }
            for r in requests
        ]
    }


@router.get("/users")
async def list_users(
    db: AsyncSession = Depends(get_db),
):
    """List all users (admin only)."""
    result = await db.execute(select(User))
    users = result.scalars().all()

    return {
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "display_name": u.display_name,
                "role": u.role.value,
                "created_at": u.created_at.isoformat(),
                "disabled_at": u.disabled_at.isoformat() if u.disabled_at else None,
            }
            for u in users
        ]
    }


@router.get("/token-usage")
async def get_token_usage(
    db: AsyncSession = Depends(get_db),
):
    """Get global token usage (admin only)."""
    result = await db.execute(
        select(
            TokenLedger.user_id,
            func.sum(TokenLedger.estimated_tokens).label("total_tokens"),
            func.sum(TokenLedger.total_cost_micros).label("total_cost"),
        )
        .group_by(TokenLedger.user_id)
    )
    usage = result.all()

    return {
        "by_user": [
            {
                "user_id": u.user_id,
                "total_tokens": u.total_tokens,
                "total_cost_micros": u.total_cost,
            }
            for u in usage
        ]
    }
