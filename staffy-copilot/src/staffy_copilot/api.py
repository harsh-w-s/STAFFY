"""HTTP endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from staffy_copilot import repository
from staffy_copilot.auth import CurrentUser, CurrentUserDep, require_roles
from staffy_copilot.db import get_session
from staffy_copilot.models import Conversation
from staffy_copilot.schemas import (
    AuditLogOut,
    ConversationCreate,
    ConversationDetail,
    ConversationOut,
    MeOut,
    MessageCreate,
    MessageOut,
)

SessionDep = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter()


@router.get("/health", tags=["health"])
async def health(session: SessionDep) -> JSONResponse:
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "degraded", "database": "unreachable"},
        )
    return JSONResponse(content={"status": "ok", "database": "ok"})


@router.get("/me", response_model=MeOut, tags=["auth"])
async def me(user: CurrentUserDep) -> MeOut:
    return MeOut(username=user.username, role=user.role)


async def _owned_conversation(
    session: AsyncSession, conversation_id: uuid.UUID, user: CurrentUser, *, with_messages=False
) -> Conversation:
    conversation = await repository.get_conversation(
        session, conversation_id, user.username, with_messages=with_messages
    )
    if conversation is None:
        # 404 (not 403) so users cannot probe which conversation ids exist.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return conversation


@router.post(
    "/conversations",
    response_model=ConversationOut,
    status_code=status.HTTP_201_CREATED,
    tags=["conversations"],
)
async def create_conversation(body: ConversationCreate, user: CurrentUserDep, session: SessionDep):
    return await repository.create_conversation(session, user.username, body.title)


@router.get("/conversations", response_model=list[ConversationOut], tags=["conversations"])
async def list_conversations(user: CurrentUserDep, session: SessionDep):
    return await repository.list_conversations(session, user.username)


@router.get(
    "/conversations/{conversation_id}", response_model=ConversationDetail, tags=["conversations"]
)
async def get_conversation(conversation_id: uuid.UUID, user: CurrentUserDep, session: SessionDep):
    return await _owned_conversation(session, conversation_id, user, with_messages=True)


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["conversations"],
)
async def delete_conversation(
    conversation_id: uuid.UUID, user: CurrentUserDep, session: SessionDep
) -> Response:
    conversation = await _owned_conversation(session, conversation_id, user)
    await repository.delete_conversation(session, conversation)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageOut,
    status_code=status.HTTP_201_CREATED,
    tags=["conversations"],
)
async def add_message(
    conversation_id: uuid.UUID, body: MessageCreate, user: CurrentUserDep, session: SessionDep
):
    """Store a user message. (Step 2 replaces this with a streaming chat endpoint.)"""
    conversation = await _owned_conversation(session, conversation_id, user)
    return await repository.add_message(session, conversation, "user", body.content)


@router.get("/audit-log", response_model=list[AuditLogOut], tags=["audit"])
async def audit_log(
    session: SessionDep,
    _: Annotated[CurrentUser, Depends(require_roles("ADMIN"))],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await repository.list_audit_log(session, limit, offset)
