"""Seed script for creating initial test data."""

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select

from app.models import Base, User, Pool, PoolMembership, UserRole
from app.database import Base


async def main():
    """Create initial test data."""
    from app.settings import get_settings
    from app.database import AsyncSessionLocal, engine

    settings = get_settings()

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create test users
    async with AsyncSessionLocal() as session:
        # Admin user
        admin = User(
            email="admin@example.com",
            display_name="Admin User",
            role=UserRole.ADMIN,
        )
        session.add(admin)

        # Sender user
        sender = User(
            email="sender@example.com",
            display_name="Test Sender",
            role=UserRole.SENDER,
        )
        session.add(sender)

        # Responder users
        responder1 = User(
            email="responder1@example.com",
            display_name="Responder One",
            role=UserRole.RESPONDER,
        )
        session.add(responder1)

        responder2 = User(
            email="responder2@example.com",
            display_name="Responder Two",
            role=UserRole.RESPONDER,
        )
        session.add(responder2)

        await session.flush()

        # Create public pool
        pool = Pool(
            slug="general",
            name="General Pool",
            description="General purpose requests",
            visibility="public",
            mode="claim_then_answer",
            created_by=admin.id,
        )
        session.add(pool)
        await session.flush()

        # Add memberships
        pool_memberships = [
            PoolMembership(pool_id=pool.id, user_id=admin.id, role="owner", responder_status="online"),
            PoolMembership(pool_id=pool.id, user_id=sender.id, role="member"),
            PoolMembership(pool_id=pool.id, user_id=responder1.id, role="member", responder_status="online"),
            PoolMembership(pool_id=pool.id, user_id=responder2.id, role="member", responder_status="online"),
        ]
        for membership in pool_memberships:
            session.add(membership)

        await session.commit()

        print("Seed data created:")
        print(f"  Admin: admin@example.com")
        print(f"  Sender: sender@example.com")
        print(f"  Responder 1: responder1@example.com")
        print(f"  Responder 2: responder2@example.com")
        print(f"  Pool: {pool.name} (id={pool.id})")


if __name__ == "__main__":
    asyncio.run(main())
