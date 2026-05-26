"""OpenAI-compatible API facade service."""

from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    HumanRequest, Conversation, User, Message,
    RequestStatus, MessageType
)
from app.services.request_service import RequestService
from app.settings import get_settings


class OpenAICompatService:
    """Service for OpenAI-compatible API responses."""

    def __init__(self, db: AsyncSession, settings=get_settings()):
        self.db = db
        self.settings = settings
        self.request_service = RequestService(db, settings)

    async def create_chat_completion(
        self,
        sender_id: int,
        pool_id: int,
        messages: list[dict],
        conversation_id: Optional[int] = None,
        max_wait_seconds: int = 0,
        abort_previous_pending: bool = True,
    ) -> dict:
        """
        Create a chat completion response.
        Returns immediately with placeholder for async human response.
        """
        # Validate messages
        if not messages:
            raise ValueError("Messages array is required")

        # Get the last user message as the prompt
        user_messages = [m for m in messages if m.get("role") == "user"]
        if not user_messages:
            raise ValueError("At least one user message is required")

        prompt_text = user_messages[-1].get("content", "")
        if not prompt_text:
            raise ValueError("Prompt content is required")

        # Get or create conversation
        if conversation_id:
            result = await self.db.execute(
                select(Conversation).where(Conversation.id == conversation_id)
            )
            conversation = result.scalar_one_or_none()
            if not conversation:
                raise ValueError(f"Conversation {conversation_id} not found")
        else:
            conversation = Conversation(
                sender_id=sender_id,
                title=self._generate_title(prompt_text),
            )
            self.db.add(conversation)
            await self.db.flush()

        # Increment generation
        current_generation = conversation.active_generation + 1

        # Create request
        request = await self.request_service.create_request(
            conversation=conversation,
            sender_id=sender_id,
            pool_id=pool_id,
            prompt_text=prompt_text,
            generation=current_generation,
            abort_previous_pending=abort_previous_pending,
        )

        await self.db.commit()

        # Build response
        return self._build_chat_completion_response(request, prompt_text)

    def _generate_title(self, prompt: str) -> str:
        """Generate a conversation title from the prompt."""
        # Take first 50 chars or first sentence
        title = prompt.strip()[:50]
        if len(prompt) > 50 and " " in prompt[50:]:
            title = prompt[:prompt.index(" ", 50)]
        return title or "New Conversation"

    def _build_chat_completion_response(
        self,
        request: HumanRequest,
        prompt_text: str,
    ) -> dict:
        """Build OpenAI-compatible chat completion response."""
        # Calculate estimated tokens
        prompt_tokens = (len(prompt_text) + 3) // 4
        placeholder_tokens = (len(request.prompt_text) + 3) // 4

        # Get placeholder message content
        placeholder_content = f"Waiting for a human responder. Request ID: {request.id}. Status: {request.status.value}."

        return {
            "id": f"chatcmpl_human_{request.id}",
            "object": "chat.completion",
            "created": int(request.created_at.timestamp()),
            "model": "human-pool/general",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": placeholder_content,
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": placeholder_tokens,
                "total_tokens": prompt_tokens + placeholder_tokens,
            },
            "human_status": {
                "request_id": str(request.id),
                "status": request.status.value,
                "poll_after_seconds": 30,
                "expires_at": request.expires_at.isoformat() if request.expires_at else None,
            },
        }

    async def get_request_status(self, request_id: int) -> Optional[dict]:
        """Get current status of a request with latest message."""
        result = await self.db.execute(
            select(HumanRequest)
            .where(HumanRequest.id == request_id)
        )
        request = result.scalar_one_or_none()

        if not request:
            return None

        # Get latest message for this request
        from sqlalchemy import select
        result = await self.db.execute(
            select(Message)
            .where(Message.request_id == request_id)
            .order_by(Message.created_at.desc())
            .limit(1)
        )
        latest_message = result.scalar_one_or_none()

        return {
            "request_id": str(request.id),
            "status": request.status.value,
            "generation": request.generation,
            "created_at": request.created_at.isoformat(),
            "updated_at": request.updated_at.isoformat(),
            "expires_at": request.expires_at.isoformat() if request.expires_at else None,
            "answered_at": request.answered_at.isoformat() if request.answered_at else None,
            "latest_message": {
                "role": latest_message.role if latest_message else None,
                "content": latest_message.content if latest_message else None,
                "type": latest_message.message_type.value if latest_message else None,
                "created_at": latest_message.created_at.isoformat() if latest_message else None,
            } if latest_message else None,
        }

    def build_openai_response(self, request: HumanRequest) -> dict:
        """Build OpenAI-shaped response for GET /human-requests/{id}/openai."""
        prompt_tokens = (len(request.prompt_text) + 3) // 4

        # Get latest message
        from sqlalchemy import select
        result = self.db.execute(
            select(Message)
            .where(Message.request_id == request.id)
            .order_by(Message.created_at.desc())
            .limit(1)
        )
        latest_message = result.scalar_one_or_none()

        if not latest_message:
            content = "No response yet."
            finish_reason = "stop"
        elif latest_message.message_type == MessageType.HUMAN_ANSWER:
            content = latest_message.content
            finish_reason = "stop"
        elif latest_message.message_type == MessageType.PLACEHOLDER:
            content = latest_message.content
            finish_reason = "stop"
        elif latest_message.message_type == MessageType.CANCELLATION:
            content = latest_message.content
            finish_reason = "stop"
        else:
            content = latest_message.content
            finish_reason = "stop"

        completion_tokens = (len(content) + 3) // 4

        return {
            "id": f"chatcmpl_human_{request.id}",
            "object": "chat.completion",
            "created": int(request.created_at.timestamp()),
            "model": "human-pool/general",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": content,
                    },
                    "finish_reason": finish_reason,
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        }
