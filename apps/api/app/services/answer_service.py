"""Service for managing answers."""

from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.models import (
    HumanRequest, Answer, Assignment, Message,
    RequestStatus, AssignmentStatus, AnswerStatus, MessageType,
    TokenCategory, TokenLedger, EventLog
)
from app.settings import get_settings


class AnswerService:
    """Service for submitting and managing answers."""

    def __init__(self, db: AsyncSession, settings=get_settings()):
        self.db = db
        self.settings = settings

    async def submit_answer(
        self,
        request_id: int,
        responder_id: int,
        content_markdown: str,
    ) -> Optional[Answer]:
        """
        Submit an answer for a claimed request.
        Returns None if request cannot be answered.
        """
        # Verify request can be answered
        request = await self.get_request(request_id)
        if not request:
            return None

        # Check request status
        if request.status not in [RequestStatus.CLAIMED, RequestStatus.ANSWERING]:
            return None

        # Check if request was aborted/cancelled/expired
        if request.status in [RequestStatus.ABORTED, RequestStatus.CANCELLED, RequestStatus.EXPIRED]:
            return None

        # Verify responder has the assignment
        result = await self.db.execute(
            select(Assignment)
            .where(
                Assignment.request_id == request_id,
                Assignment.responder_id == responder_id,
                Assignment.status == AssignmentStatus.ACTIVE,
            )
        )
        assignment = result.scalar_one_or_none()

        if not assignment:
            return None

        # Convert markdown to text (simple strip for MVP)
        content_text = self._markdown_to_text(content_markdown)

        # Create answer
        answer = Answer(
            request_id=request_id,
            responder_id=responder_id,
            content_markdown=content_markdown,
            content_text=content_text,
            status=AnswerStatus.SUBMITTED,
            submitted_at=datetime.utcnow(),
        )
        self.db.add(answer)

        # Update assignment status
        assignment.status = AssignmentStatus.ANSWERED

        # Update request status
        request.status = RequestStatus.ANSWERED
        request.answered_at = datetime.utcnow()
        request.selected_answer_id = answer.id

        # Create visible message for sender
        message = Message(
            conversation_id=request.conversation_id,
            request_id=request_id,
            role="assistant",
            content=content_markdown,
            message_type=MessageType.HUMAN_ANSWER,
            generation=request.generation,
            visible_to_sender=True,
        )
        self.db.add(message)

        # Create token ledger entry
        await self._create_answer_token_entry(
            request.sender_id,
            request.conversation_id,
            request_id,
            message.id,
            content_markdown,
        )

        # Log event
        await self._log_event(request_id, responder_id, "answer_submitted", {
            "answer_id": answer.id,
        })

        await self.db.flush()
        return answer

    async def _markdown_to_text(self, markdown: str) -> str:
        """Simple markdown to text conversion for storage."""
        # For MVP, just strip basic markdown
        import re
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', markdown)  # Bold
        text = re.sub(r'\*([^*]+)\*', r'\1', text)  # Italic
        text = re.sub(r'`([^`]+)`', r'\1', text)  # Code
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)  # Links
        text = re.sub(r'#+\s*', '', text)  # Headers
        return text.strip()

    async def _create_answer_token_entry(
        self,
        user_id: int,
        conversation_id: int,
        request_id: int,
        message_id: int,
        content: str,
    ):
        """Create token ledger entry for answer."""
        char_count = len(content)
        tokens = (char_count + 3) // 4

        entry = TokenLedger(
            user_id=user_id,
            conversation_id=conversation_id,
            request_id=request_id,
            message_id=message_id,
            category=TokenCategory.HUMAN_ANSWER_OUTPUT,
            char_count=char_count,
            estimated_tokens=tokens,
            billable_tokens=tokens,
            unit_price_micros=self.settings.token_output_price_micros,
            total_cost_micros=tokens * self.settings.token_output_price_micros,
            tokenizer_name="approximate",
        )
        self.db.add(entry)

    async def _log_event(self, request_id: int, actor_id: int, event_type: str, data: dict):
        """Log an event."""
        from app.models import EventLog
        event = EventLog(
            request_id=request_id,
            actor_user_id=actor_id,
            event_type=event_type,
            event_data=data,
        )
        self.db.add(event)

    async def get_request(self, request_id: int) -> Optional[HumanRequest]:
        """Get a request by ID."""
        result = await self.db.execute(
            select(HumanRequest)
            .where(HumanRequest.id == request_id)
        )
        return result.scalar_one_or_none()

    async def mark_answer_selected(self, answer_id: int) -> Optional[Answer]:
        """Mark an answer as selected (for multiple-answer scenarios)."""
        result = await self.db.execute(
            select(Answer)
            .where(Answer.id == answer_id)
        )
        answer = result.scalar_one_or_none()

        if not answer:
            return None

        # Unselect any other answers for this request
        await self.db.execute(
            update(Answer)
            .where(Answer.request_id == answer.request_id)
            .values(selected_at=None)
        )

        answer.status = AnswerStatus.SELECTED
        answer.selected_at = datetime.utcnow()

        # Update request
        result = await self.db.execute(
            select(HumanRequest)
            .where(HumanRequest.id == answer.request_id)
        )
        request = result.scalar_one_or_none()
        if request:
            request.selected_answer_id = answer_id
            request.status = RequestStatus.DELIVERED
            request.delivered_at = datetime.utcnow()

        await self.db.flush()
        return answer

    async def reject_answer(self, answer_id: int, reason: str) -> Optional[Answer]:
        """Reject an answer."""
        result = await self.db.execute(
            select(Answer)
            .where(Answer.id == answer_id)
        )
        answer = result.scalar_one_or_none()

        if not answer:
            return None

        answer.status = AnswerStatus.REJECTED

        # Reset request to waiting
        result = await self.db.execute(
            select(HumanRequest)
            .where(HumanRequest.id == answer.request_id)
        )
        request = result.scalar_one_or_none()
        if request:
            request.status = RequestStatus.WAITING_FOR_RESPONDER
            request.selected_answer_id = None

        await self.db.flush()
        return answer
