"""Request/response models for the HTTP API."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    tool_data: dict[str, Any] | None
    created_at: datetime


class PendingActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tool: str
    summary: str
    created_at: datetime


class ConversationDetail(ConversationOut):
    messages: list[MessageOut]
    pending_actions: list[PendingActionOut] = []


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: str
    action: str
    task_id: int | None
    request: dict[str, Any] | None
    status: str
    error: str | None
    conversation_id: uuid.UUID | None
    created_at: datetime


class MeOut(BaseModel):
    username: str
    role: str
