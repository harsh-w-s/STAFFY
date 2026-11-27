"""Database access for conversations, messages and the audit log."""

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from staffy_copilot.auth import CurrentUser
from staffy_copilot.models import AuditLog, Conversation, Message

DEFAULT_TITLE = "New conversation"


async def create_conversation(
    session: AsyncSession, username: str, title: str | None
) -> Conversation:
    conversation = Conversation(username=username, title=title or DEFAULT_TITLE)
    session.add(conversation)
    await session.commit()
    return conversation


async def list_conversations(session: AsyncSession, username: str) -> list[Conversation]:
    result = await session.scalars(
        select(Conversation)
        .where(Conversation.username == username)
        .order_by(Conversation.updated_at.desc())
    )
    return list(result)


async def get_conversation(
    session: AsyncSession, conversation_id: uuid.UUID, username: str, *, with_messages: bool = False
) -> Conversation | None:
    """Return the conversation only if it belongs to `username`."""
    query = select(Conversation).where(
        Conversation.id == conversation_id, Conversation.username == username
    )
    if with_messages:
        query = query.options(
            selectinload(Conversation.messages), selectinload(Conversation.pending_actions)
        )
    return await session.scalar(query)


async def delete_conversation(session: AsyncSession, conversation: Conversation) -> None:
    await session.delete(conversation)
    await session.commit()


async def add_message(
    session: AsyncSession,
    conversation: Conversation,
    role: str,
    content: str,
    *,
    tool_data: dict[str, Any] | None = None,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
) -> Message:
    message = Message(
        conversation_id=conversation.id,
        role=role,
        content=content,
        tool_data=tool_data,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
    session.add(message)
    conversation.updated_at = func.now()
    await session.commit()
    await session.refresh(message)
    return message


async def record_audit(
    session: AsyncSession,
    user: CurrentUser,
    action: str,
    status: str,
    *,
    task_id: int | None = None,
    request: dict[str, Any] | None = None,
    error: str | None = None,
    conversation_id: uuid.UUID | None = None,
) -> AuditLog:
    entry = AuditLog(
        username=user.username,
        role=user.role,
        action=action,
        status=status,
        task_id=task_id,
        request=request,
        error=error,
        conversation_id=conversation_id,
    )
    session.add(entry)
    await session.commit()
    return entry


async def list_audit_log(session: AsyncSession, limit: int, offset: int) -> list[AuditLog]:
    result = await session.scalars(
        select(AuditLog).order_by(AuditLog.id.desc()).limit(limit).offset(offset)
    )
    return list(result)
