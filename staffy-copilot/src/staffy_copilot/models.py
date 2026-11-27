"""Database tables owned by the copilot. Staffy's own data stays in the Spring backend."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Owner, taken from the JWT subject. Conversations are only visible to their owner.
    username: Mapped[str] = mapped_column(String(100), index=True)
    title: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Message.id",
    )
    # Proposed writes still waiting for the user (read-only view for the API).
    pending_actions: Mapped[list["PendingAction"]] = relationship(
        primaryjoin="and_(Conversation.id == PendingAction.conversation_id, "
        "PendingAction.status == 'pending')",
        viewonly=True,
        order_by="PendingAction.created_at",
    )


class Message(Base):
    __tablename__ = "messages"

    # Sequential id gives a stable order even when messages share a timestamp.
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    # "user", "assistant" or "tool"
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    # Tool calls requested by the model, or the tool result this message carries.
    tool_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    # LLM token usage for assistant messages, so cost per conversation can be tracked.
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    conversation: Mapped[Conversation] = relationship(back_populates="messages")


class AuditLog(Base):
    """One row per action the copilot attempted on a user's behalf."""

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(100), index=True)
    role: Mapped[str] = mapped_column(String(20))
    # Tool name, e.g. "update_task_status" or "create_task".
    action: Mapped[str] = mapped_column(String(50))
    task_id: Mapped[int | None] = mapped_column(BigInteger)
    request: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    # "success", "denied" (Spring said 401/403) or "error"
    status: Mapped[str] = mapped_column(String(20))
    error: Mapped[str | None] = mapped_column(Text)
    conversation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("conversations.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class PendingAction(Base):
    """A write the model proposed. It only runs after the user confirms it in the UI."""

    __tablename__ = "pending_actions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    username: Mapped[str] = mapped_column(String(100))
    # Tool name: "update_task_status" or "create_task".
    tool: Mapped[str] = mapped_column(String(50))
    # Validated arguments the action will run with.
    args: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # Human-readable description shown on the confirmation card.
    summary: Mapped[str] = mapped_column(Text)
    # "pending", "executing", "confirmed", "rejected", "failed" or "expired"
    status: Mapped[str] = mapped_column(String(20), default="pending")
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
