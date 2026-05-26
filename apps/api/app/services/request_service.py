"""Service for managing human requests."""

from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from app.models import (
    HumanRequest, Conversation, Message, User, Pool,
    RequestStatus, MessageType, TokenCategory, TokenLedger, EventLog, Assignment,
    AssignmentStatus
)
from app.settings import get_settings


class RequestService:
    """Service for creating and managing human requests."""

    def __init__(self, db: AsyncSession, settings=get_settings()):
        self.db = db
        self.settings = settings

    async def create_request(
        self,
        conversation: Conversation,
        sender_id: int,
        pool_id: int,
        prompt_text: str,
        generation: int,
        supersedes_request_id: Optional[int] = None,
        abort_previous_pending: bool = False,
    ) -> HumanRequest:
        """Create a new human request."""
        # If aborting previous pending, abort older requests in this conversation
        if abort_previous_pending and conversation.active_generation > generation - 1:
            await self._abort_older_pending(conversation.id, generation - 1)

        # Update conversation generation
        conversation.active_generation = generation
        conversation.updated_at = datetime.utcnow()

        # Calculate normalized hash for deduplication
        prompt_hash = self._hash_prompt(prompt_text)

        # Create the request
        expires_at = datetime.utcnow() + timedelta(seconds=self.settings.request_default_expires_in)

        request = HumanRequest(
            conversation_id=conversation.id,
            sender_id=sender_id,
            pool_id=pool_id,
            generation=generation,
            supersedes_request_id=supersedes_request_id,
            status=RequestStatus.QUEUED,
            prompt_text=prompt_text,
            normalized_prompt_hash=prompt_hash,
            expires_at=expires_at,
        )

        self.db.add(request)
        await self.db.flush()

        # Create sender message
        sender_message = Message(
            conversation_id=conversation.id,
            request_id=request.id,
            role="user",
            content=prompt_text,
            message_type=MessageType.SENDER_PROMPT,
            generation=generation,
        )
        self.db.add(sender_message)

        # Create placeholder assistant message
        placeholder_text = "Waiting for a human responder. Request ID: {}. Status: waiting_for_responder.".format(request.id)
        placeholder_message = Message(
            conversation_id=conversation.id,
            request_id=request.id,
            role="assistant",
            content=placeholder_text,
            message_type=MessageType.PLACEHOLDER,
            generation=generation,
        )
        self.db.add(placeholder_message)

        # Update request status to waiting_for_responder
        request.status = RequestStatus.WAITING_FOR_RESPONDER

        # Create token ledger entries
        await self._create_token_ledger_entries(
            sender_id, conversation.id, request.id,
            sender_message.id, placeholder_message.id, prompt_text, placeholder_text
        )

        # Log event
        await self._log_event(request.id, sender_id, "request_created", {
            "generation": generation,
            "supersedes": supersedes_request_id,
            "pool_id": pool_id,
        })

        await self.db.flush()
        return request

    async def _abort_older_pending(self, conversation_id: int, current_generation: int):
        """Abort older pending requests in a conversation."""
        await self.db.execute(
            update(HumanRequest)
            .where(
                HumanRequest.conversation_id == conversation_id,
                HumanRequest.generation < current_generation,
                HumanRequest.status.in_([
                    RequestStatus.QUEUED,
                    RequestStatus.WAITING_FOR_RESPONDER,
                    RequestStatus.CLAIMED,
                    RequestStatus.ANSWERING,
                ])
            )
            .values(
                status=RequestStatus.ABORTED,
                aborted_at=datetime.utcnow(),
            )
        )

        # Update any assignments for aborted requests
        await self.db.execute(
            update(Assignment)
            .where(
                Assignment.request_id.in_(
                    select(HumanRequest.id).where(
                        HumanRequest.conversation_id == conversation_id,
                        HumanRequest.generation < current_generation,
                    )
                )
            )
            .values(
                status=AssignmentStatus.ABORTED,
            )
        )

    def _hash_prompt(self, prompt: str) -> str:
        """Create a simple hash for deduplication."""
        import hashlib
        return hashlib.sha256(prompt.encode()).hexdigest()

    async def _create_token_ledger_entries(
        self,
        sender_id: int,
        conversation_id: int,
        request_id: int,
        sender_message_id: int,
        placeholder_message_id: int,
        prompt_text: str,
        placeholder_text: str,
    ):
        """Create token ledger entries for prompt and placeholder."""
        # Input prompt
        prompt_chars = len(prompt_text)
        prompt_tokens = (prompt_chars + 3) // 4  # Approximation: 4 chars per token

        input_entry = TokenLedger(
            user_id=sender_id,
            conversation_id=conversation_id,
            request_id=request_id,
            message_id=sender_message_id,
            category=TokenCategory.INPUT_PROMPT,
            char_count=prompt_chars,
            estimated_tokens=prompt_tokens,
            billable_tokens=prompt_tokens,
            unit_price_micros=self.settings.token_input_price_micros,
            total_cost_micros=prompt_tokens * self.settings.token_input_price_micros,
            tokenizer_name="approximate",
        )
        self.db.add(input_entry)

        # Placeholder output
        placeholder_chars = len(placeholder_text)
        placeholder_tokens = (placeholder_chars + 3) // 4

        placeholder_entry = TokenLedger(
            user_id=sender_id,
            conversation_id=conversation_id,
            request_id=request_id,
            message_id=placeholder_message_id,
            category=TokenCategory.PLACEHOLDER_OUTPUT,
            char_count=placeholder_chars,
            estimated_tokens=placeholder_tokens,
            billable_tokens=placeholder_tokens,
            unit_price_micros=self.settings.token_output_price_micros,
            total_cost_micros=placeholder_tokens * self.settings.token_output_price_micros,
            tokenizer_name="approximate",
        )
        self.db.add(placeholder_entry)

    async def _log_event(self, request_id: int, actor_id: int, event_type: str, data: dict):
        """Log an event to the audit log."""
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
            .options(
                selectinload(HumanRequest.conversation),
                selectinload(HumanRequest.assignment),
                selectinload(HumanRequest.answers),
            )
        )
        return result.scalar_one_or_none()

    async def cancel_request(self, request_id: int, actor_id: int) -> Optional[HumanRequest]:
        """Cancel a pending request."""
        request = await self.get_request(request_id)
        if not request:
            return None

        if request.status not in [
            RequestStatus.QUEUED,
            RequestStatus.WAITING_FOR_RESPONDER,
            RequestStatus.CLAIMED,
            RequestStatus.ANSWERING,
        ]:
            raise ValueError(f"Cannot cancel request in status {request.status}")

        request.status = RequestStatus.CANCELLED
        request.cancelled_at = datetime.utcnow()

        # Update conversation message
        await self.db.execute(
            update(Message)
            .where(
                Message.request_id == request_id,
                Message.message_type == MessageType.PLACEHOLDER,
            )
            .values(
                content=f"This request was cancelled.",
            )
        )

        # Log event
        await self._log_event(request_id, actor_id, "request_cancelled", {})

        return request
