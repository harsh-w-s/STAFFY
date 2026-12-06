"""Streaming chat and the confirm/reject endpoints for proposed writes."""

import json
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from staffy_copilot import repository
from staffy_copilot.agent import run_chat
from staffy_copilot.auth import CurrentUser, CurrentUserDep
from staffy_copilot.config import Settings, get_settings
from staffy_copilot.db import get_session, get_sessionmaker
from staffy_copilot.models import Conversation, PendingAction
from staffy_copilot.schemas import MessageCreate
from staffy_copilot.staffy_client import StaffyApiError, StaffyClient, StaffyClientDep
from staffy_copilot.tools import ToolContext, execute_action

router = APIRouter(tags=["chat"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]

# Key for the app-wide daily cap (shared by every user).
GLOBAL_KEY = "__all_users__"


def _sse(event: dict[str, Any]) -> str:
    return f"event: {event['type']}\ndata: {json.dumps(event, default=str)}\n\n"


@router.post("/conversations/{conversation_id}/chat")
async def chat(
    conversation_id: uuid.UUID,
    body: MessageCreate,
    request: Request,
    user: CurrentUserDep,
    client: StaffyClientDep,
    session: SessionDep,
    settings: SettingsDep,
) -> StreamingResponse:
    """Send a message and stream the copilot's reply as Server-Sent Events."""
    if await repository.get_conversation(session, conversation_id, user.username) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    limiter = request.app.state.rate_limiter
    if not limiter.allow(user.username):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="You've sent a lot of messages. Please wait a bit and try again.",
            headers={"Retry-After": str(limiter.retry_after(user.username))},
        )
    daily = request.app.state.daily_limiter
    if settings.chat_daily_limit > 0 and not daily.allow(GLOBAL_KEY):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="The copilot has reached today's message limit. Please try again tomorrow.",
            headers={"Retry-After": str(daily.retry_after(GLOBAL_KEY))},
        )

    llm = request.app.state.llm
    ctx = ToolContext(client=client, role=user.role)

    async def events() -> AsyncIterator[str]:
        # Own session: the request-scoped one may close before the stream ends.
        async with get_sessionmaker()() as stream_session:
            conversation = await repository.get_conversation(
                stream_session, conversation_id, user.username
            )
            async for event in run_chat(
                session=stream_session,
                llm=llm,
                ctx=ctx,
                username=user.username,
                conversation=conversation,
                content=body.content,
                settings=settings,
            ):
                yield _sse(event)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


class ActionResult(BaseModel):
    action_id: uuid.UUID
    status: str  # confirmed, rejected, failed, expired
    message: str
    result: dict[str, Any] | None = None


async def _claim_pending_action(
    session: AsyncSession, action_id: uuid.UUID, user: CurrentUser
) -> PendingAction:
    """Atomically move the action from pending to executing, so a double-click runs it once."""
    claimed = await session.scalar(
        update(PendingAction)
        .where(
            PendingAction.id == action_id,
            PendingAction.username == user.username,
            PendingAction.status == "pending",
        )
        .values(status="executing")
        .returning(PendingAction.id)
    )
    await session.commit()
    if claimed is None:
        existing = await session.scalar(
            select(PendingAction).where(
                PendingAction.id == action_id, PendingAction.username == user.username
            )
        )
        if existing is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action not found")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=f"Action already {existing.status}"
        )
    return await session.get(PendingAction, action_id, populate_existing=True)


async def _finish(
    session: AsyncSession,
    action: PendingAction,
    new_status: str,
    message: str,
    result: dict[str, Any] | None = None,
) -> ActionResult:
    action.status = new_status
    action.result = result
    action.resolved_at = datetime.now(UTC)
    conversation = await session.get(Conversation, action.conversation_id)
    await repository.add_message(session, conversation, "assistant", message)  # commits
    return ActionResult(action_id=action.id, status=new_status, message=message, result=result)


@router.post("/actions/{action_id}/confirm", response_model=ActionResult)
async def confirm_action(
    action_id: uuid.UUID,
    user: CurrentUserDep,
    client: StaffyClientDep,
    session: SessionDep,
    settings: SettingsDep,
) -> ActionResult:
    """Run a proposed write. Spring checks the permission with the confirming user's token."""
    action = await _claim_pending_action(session, action_id, user)
    ttl = timedelta(minutes=settings.pending_action_ttl_minutes)
    if datetime.now(UTC) - action.created_at > ttl:
        return await _finish(
            session,
            action,
            "expired",
            f"That request expired, so nothing changed: {action.summary}.",
        )
    return await _execute(session, client, user, action)


async def _execute(
    session: AsyncSession, client: StaffyClient, user: CurrentUser, action: PendingAction
) -> ActionResult:
    audit = {
        "user": user,
        "action": action.tool,
        "task_id": action.args.get("task_id"),
        "request": action.args,
        "conversation_id": action.conversation_id,
    }
    try:
        result = await execute_action(client, action.tool, action.args)
    except StaffyApiError as exc:
        denied = exc.status_code in (401, 403)
        await repository.record_audit(
            session, status="denied" if denied else "error", error=exc.message, **audit
        )
        return await _finish(session, action, "failed", f"Staffy didn't allow that: {exc.message}")

    if action.tool == "create_task" and isinstance(result, dict):
        audit["task_id"] = result.get("id")
    await repository.record_audit(session, status="success", **audit)
    done = f"Done: {action.summary}."
    if action.tool == "create_task" and isinstance(result, dict) and result.get("id"):
        who = action.args.get("assignee_name")
        done = f'Done: created task #{result["id"]} "{result.get("title")}" for {who}.'
    return await _finish(session, action, "confirmed", done, result)


@router.post("/actions/{action_id}/reject", response_model=ActionResult)
async def reject_action(
    action_id: uuid.UUID, user: CurrentUserDep, session: SessionDep
) -> ActionResult:
    action = await _claim_pending_action(session, action_id, user)
    await repository.record_audit(
        session,
        user,
        action.tool,
        "rejected",
        task_id=action.args.get("task_id"),
        request=action.args,
        conversation_id=action.conversation_id,
    )
    return await _finish(
        session, action, "rejected", f"Cancelled. Nothing changed: {action.summary}."
    )
