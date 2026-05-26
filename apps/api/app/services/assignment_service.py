"""Service for managing responder assignments."""

from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, insert
from sqlalchemy.exc import IntegrityError

from app.models import (
    HumanRequest, Assignment, PoolMembership, User,
    RequestStatus, AssignmentStatus, TokenCategory, TokenLedger, EventLog
)
from app.settings import get_settings


class AssignmentService:
    """Service for claiming and managing assignments."""

    def __init__(self, db: AsyncSession, settings=get_settings()):
        self.db = db
        self.settings = settings

    async def claim_request(self, request_id: int, responder_id: int) -> Optional[Assignment]:
        """
        Claim a request. Only one responder can claim at a time.
        Uses database-level constraints for concurrency safety.
        """
        # Verify request is claimable
        request = await self.get_request(request_id)
        if not request:
            return None

        if request.status not in [RequestStatus.WAITING_FOR_RESPONDER, RequestStatus.QUEUED]:
            return None

        # Verify responder is in the pool
        membership = await self.get_pool_membership(request.pool_id, responder_id)
        if not membership:
            return None

        # Create assignment (will fail if already claimed due to unique constraint)
        try:
            claim_expires_at = datetime.utcnow() + timedelta(seconds=self.settings.claim_timeout)

            assignment = Assignment(
                request_id=request_id,
                responder_id=responder_id,
                status=AssignmentStatus.ACTIVE,
                expires_at=claim_expires_at,
            )
            self.db.add(assignment)

            # Update request status
            request.status = RequestStatus.CLAIMED
            request.claim_expires_at = claim_expires_at

            # Update responder membership status
            membership.responder_status = "busy"
            membership.last_seen_at = datetime.utcnow()

            await self.db.flush()
            return assignment

        except IntegrityError:
            # Another responder claimed it first
            await self.db.rollback()
            return None

    async def get_request(self, request_id: int) -> Optional[HumanRequest]:
        """Get a request by ID."""
        result = await self.db.execute(
            select(HumanRequest)
            .where(HumanRequest.id == request_id)
        )
        return result.scalar_one_or_none()

    async def get_pool_membership(self, pool_id: int, user_id: int) -> Optional[PoolMembership]:
        """Get pool membership for a user."""
        result = await self.db.execute(
            select(PoolMembership)
            .where(
                PoolMembership.pool_id == pool_id,
                PoolMembership.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def release_assignment(self, assignment_id: int) -> Optional[Assignment]:
        """Release an assignment back to the pool."""
        result = await self.db.execute(
            select(Assignment)
            .where(Assignment.id == assignment_id)
        )
        assignment = result.scalar_one_or_none()

        if not assignment:
            return None

        if assignment.status != AssignmentStatus.ACTIVE:
            return None

        assignment.status = AssignmentStatus.RELEASED
        assignment.released_at = datetime.utcnow()

        # Reset request status
        request = await self.db.execute(
            select(HumanRequest)
            .where(HumanRequest.id == assignment.request_id)
        )
        request = request.scalar_one_or_none()
        if request:
            request.status = RequestStatus.WAITING_FOR_RESPONDER
            request.claim_expires_at = None

        # Update responder status
        result = await self.db.execute(
            select(PoolMembership)
            .where(
                PoolMembership.pool_id == request.pool_id,
                PoolMembership.user_id == assignment.responder_id,
            )
        )
        membership = result.scalar_one_or_none()
        if membership:
            membership.responder_status = "online"

        await self.db.flush()
        return assignment

    async def expire_assignments(self) -> int:
        """Expire assignments past their deadline. Returns count of expired."""
        now = datetime.utcnow()

        # Find expired assignments
        result = await self.db.execute(
            select(Assignment)
            .where(
                Assignment.status == AssignmentStatus.ACTIVE,
                Assignment.expires_at < now,
            )
        )
        expired = result.scalars().all()

        for assignment in expired:
            assignment.status = AssignmentStatus.EXPIRED

            # Reset request
            request = await self.db.execute(
                select(HumanRequest)
                .where(HumanRequest.id == assignment.request_id)
            )
            request = request.scalar_one_or_none()
            if request:
                request.status = RequestStatus.EXPIRED
                request.expires_at = now

            # Update responder status
            result = await self.db.execute(
                select(PoolMembership)
                .where(
                    PoolMembership.pool_id == request.pool_id,
                    PoolMembership.user_id == assignment.responder_id,
                )
            )
            membership = result.scalar_one_or_none()
            if membership:
                membership.responder_status = "online"

        return len(expired)

    async def get_active_assignments_for_responder(self, responder_id: int) -> list[Assignment]:
        """Get all active assignments for a responder."""
        result = await self.db.execute(
            select(Assignment)
            .where(
                Assignment.responder_id == responder_id,
                Assignment.status == AssignmentStatus.ACTIVE,
            )
        )
        return list(result.scalars().all())

    async def abort_assignment(self, assignment_id: int) -> Optional[Assignment]:
        """Abort an assignment (usually because request was superseded)."""
        result = await self.db.execute(
            select(Assignment)
            .where(Assignment.id == assignment_id)
        )
        assignment = result.scalar_one_or_none()

        if not assignment:
            return None

        assignment.status = AssignmentStatus.ABORTED

        # Update request
        request = await self.db.execute(
            select(HumanRequest)
            .where(HumanRequest.id == assignment.request_id)
        )
        request = request.scalar_one_or_none()
        if request:
            request.status = RequestStatus.ABORTED
            request.aborted_at = datetime.utcnow()

        # Update responder status
        result = await self.db.execute(
            select(PoolMembership)
            .where(
                PoolMembership.pool_id == request.pool_id,
                PoolMembership.user_id == assignment.responder_id,
            )
        )
        membership = result.scalar_one_or_none()
        if membership:
            membership.responder_status = "online"

        await self.db.flush()
        return assignment
