"""Core domain models for the Human Response Platform."""

from datetime import datetime, timedelta
from enum import Enum
from typing import Optional
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Enum as SQLEnum,
    JSON,
    Boolean,
    Float,
    LargeBinary,
)
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base


class UserRole(str, Enum):
    """User roles in the system."""
    SENDER = "sender"
    RESPONDER = "responder"
    ADMIN = "admin"


class RequestStatus(str, Enum):
    """Status of a human request."""
    QUEUED = "queued"
    WAITING_FOR_RESPONDER = "waiting_for_responder"
    CLAIMED = "claimed"
    ANSWERING = "answering"
    ANSWERED = "answered"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    ABORTED = "aborted"
    EXPIRED = "expired"
    FAILED = "failed"


class AssignmentStatus(str, Enum):
    """Status of a responder assignment."""
    ACTIVE = "active"
    RELEASED = "released"
    ANSWERED = "answered"
    ABORTED = "aborted"
    EXPIRED = "expired"


class AnswerStatus(str, Enum):
    """Status of an answer."""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    SELECTED = "selected"
    STALE = "stale"
    REJECTED = "rejected"


class MessageType(str, Enum):
    """Type of a message in a conversation."""
    SENDER_PROMPT = "sender_prompt"
    PLACEHOLDER = "placeholder"
    HUMAN_ANSWER = "human_answer"
    SYSTEM_STATUS = "system_status"
    CANCELLATION = "cancellation"


class TokenCategory(str, Enum):
    """Category for token accounting."""
    INPUT_PROMPT = "input_prompt"
    PLACEHOLDER_OUTPUT = "placeholder_output"
    HUMAN_ANSWER_OUTPUT = "human_answer_output"
    SYSTEM_STATUS = "system_status"
    CANCELLATION = "cancellation"


class User(Base):
    """Platform users."""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole), default=UserRole.SENDER)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    disabled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    api_keys = relationship("APIKey", back_populates="user", lazy="select")
    conversations_sent = relationship("Conversation", foreign_keys="Conversation.sender_id", back_populates="sender")
    pool_memberships = relationship("PoolMembership", back_populates="user")
    claimed_assignments = relationship("Assignment", foreign_keys="Assignment.responder_id", back_populates="responder")


class APIKey(Base):
    """API keys for sender authentication."""
    __tablename__ = "api_keys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    prefix: Mapped[str] = mapped_column(String(8), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="api_keys")


class Pool(Base):
    """Responder pools for task distribution."""
    __tablename__ = "pools"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    visibility: Mapped[str] = mapped_column(String(20), default="public")  # public, private
    mode: Mapped[str] = mapped_column(String(50), default="claim_then_answer")
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    creator = relationship("User", foreign_keys=[created_by])
    memberships = relationship("PoolMembership", back_populates="pool")


class PoolMembership(Base):
    """Pool membership for responders."""
    __tablename__ = "pool_memberships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pool_id: Mapped[int] = mapped_column(Integer, ForeignKey("pools.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="member")  # member, moderator, owner
    responder_status: Mapped[str] = mapped_column(String(20), default="offline")  # online, idle, busy, offline
    max_active_claims: Mapped[int] = mapped_column(Integer, default=1)
    last_seen_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    pool = relationship("Pool", back_populates="memberships")
    user = relationship("User", back_populates="pool_memberships")


class Conversation(Base):
    """Conversations between senders and the platform."""
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sender_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now())
    active_generation: Mapped[int] = mapped_column(Integer, default=1)

    sender = relationship("User", foreign_keys=[sender_id], back_populates="conversations_sent")
    requests = relationship("HumanRequest", back_populates="conversation")
    messages = relationship("Message", back_populates="conversation")


class HumanRequest(Base):
    """A human request submitted by a sender."""
    __tablename__ = "human_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(Integer, ForeignKey("conversations.id"), nullable=False)
    sender_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    pool_id: Mapped[int] = mapped_column(Integer, ForeignKey("pools.id"), nullable=False)
    generation: Mapped[int] = mapped_column(Integer, nullable=False)
    supersedes_request_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("human_requests.id"), nullable=True)
    status: Mapped[RequestStatus] = mapped_column(SQLEnum(RequestStatus), default=RequestStatus.QUEUED)
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_prompt_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    placeholder_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now())
    claim_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    answer_due_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    answered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    aborted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    selected_answer_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("answers.id"), nullable=True)

    conversation = relationship("Conversation", back_populates="requests")
    sender = relationship("User", foreign_keys=[sender_id])
    pool = relationship("Pool")
    superseded_by = relationship("HumanRequest", remote_side=[id], backref="superseded_requests")
    assignment = relationship("Assignment", back_populates="request", uselist=False)
    answers = relationship("Answer", back_populates="request")


class Assignment(Base):
    """Assignment of a request to a responder."""
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[int] = mapped_column(Integer, ForeignKey("human_requests.id"), unique=True, nullable=False)
    responder_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    status: Mapped[AssignmentStatus] = mapped_column(SQLEnum(AssignmentStatus), default=AssignmentStatus.ACTIVE)
    claimed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    released_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    request = relationship("HumanRequest", back_populates="assignment")
    responder = relationship("User", foreign_keys=[responder_id])


class Answer(Base):
    """An answer submitted by a responder."""
    __tablename__ = "answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[int] = mapped_column(Integer, ForeignKey("human_requests.id"), nullable=False)
    responder_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    content_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[AnswerStatus] = mapped_column(SQLEnum(AnswerStatus), default=AnswerStatus.DRAFT)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    selected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    request = relationship("HumanRequest", back_populates="answers")
    responder = relationship("User", foreign_keys=[responder_id])


class Message(Base):
    """Messages in a conversation (includes placeholders and answers)."""
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(Integer, ForeignKey("conversations.id"), nullable=False)
    request_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("human_requests.id"), nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user, assistant, system
    content: Mapped[str] = mapped_column(Text, nullable=False)
    message_type: Mapped[MessageType] = mapped_column(SQLEnum(MessageType), nullable=False)
    generation: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    visible_to_sender: Mapped[bool] = mapped_column(Boolean, default=True)

    conversation = relationship("Conversation", back_populates="messages")
    request = relationship("HumanRequest")


class EventLog(Base):
    """Audit log for system events."""
    __tablename__ = "event_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("human_requests.id"), nullable=True)
    actor_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    event_data: Mapped[dict] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TokenLedger(Base):
    """Token accounting ledger."""
    __tablename__ = "token_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    conversation_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("conversations.id"), nullable=True)
    request_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("human_requests.id"), nullable=True)
    message_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("messages.id"), nullable=True)
    category: Mapped[TokenCategory] = mapped_column(SQLEnum(TokenCategory), nullable=False)
    char_count: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    billable_tokens: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    unit_price_micros: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_cost_micros: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    tokenizer_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
