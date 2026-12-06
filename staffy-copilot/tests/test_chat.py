"""Agent loop and confirm flow, with a scripted fake LLM and a mocked Spring backend."""

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
import respx
from sqlalchemy import select, update

from staffy_copilot.db import get_sessionmaker
from staffy_copilot.llm import LLMUnavailableError, TextDelta, ToolCall, ToolCalls, Usage
from staffy_copilot.main import app
from staffy_copilot.models import AuditLog, PendingAction
from tests.conftest import auth

SPRING = "http://staffy.test"


class FakeLLM:
    """Plays back one scripted response per model call and records what it was sent."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls: list[list[dict]] = []

    async def stream(self, messages, tools):
        self.calls.append(messages)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        for event in response:
            yield event


def say(text, usage=(10, 5)):
    return [TextDelta(text[: len(text) // 2]), TextDelta(text[len(text) // 2 :]), Usage(*usage)]


def call(name, **args):
    return [ToolCalls([ToolCall(id=f"call_{name}", name=name, arguments=json.dumps(args))])]


def parse_sse(body: str) -> list[dict]:
    return [
        json.loads(line[len("data: ") :]) for line in body.splitlines() if line.startswith("data: ")
    ]


@pytest.fixture
async def chat(client, db):
    app.state.rate_limiter.reset()
    app.state.daily_limiter.reset()

    async def send(llm, content="hi", headers=None, conversation_id=None):
        headers = headers or auth("emma", "EMPLOYEE")
        if conversation_id is None:
            created = await client.post("/conversations", json={}, headers=headers)
            conversation_id = created.json()["id"]
        app.state.llm = llm
        response = await client.post(
            f"/conversations/{conversation_id}/chat", json={"content": content}, headers=headers
        )
        return conversation_id, response

    return send


async def test_plain_answer_streams_and_is_saved(client, chat):
    llm = FakeLLM(say("Hello there!"))
    conversation_id, response = await chat(llm, "Hi copilot")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(response.text)
    assert "".join(e["text"] for e in events if e["type"] == "token") == "Hello there!"
    assert events[-1] == {"type": "done", "input_tokens": 10, "output_tokens": 5}

    detail = (await client.get(f"/conversations/{conversation_id}", headers=auth("emma"))).json()
    assert detail["title"] == "Hi copilot"
    assert [(m["role"], m["content"]) for m in detail["messages"]] == [
        ("user", "Hi copilot"),
        ("assistant", "Hello there!"),
    ]
    # The system prompt carries the user's identity and role.
    assert "emma (role: EMPLOYEE)" in llm.calls[0][0]["content"]


@respx.mock
async def test_read_tool_result_is_fed_back_to_the_model(chat):
    respx.get(f"{SPRING}/tasks/my-tasks").mock(
        return_value=httpx.Response(200, json={"content": [{"id": 7, "title": "Fix login"}]})
    )
    llm = FakeLLM(call("get_my_tasks"), say("Work on #7 Fix login."))
    _, response = await chat(llm, "What should I work on?")
    events = parse_sse(response.text)
    assert {"type": "tool", "name": "get_my_tasks", "label": "Looking up your tasks"} in events

    second_call = llm.calls[1]
    assert second_call[-2]["tool_calls"][0]["function"]["name"] == "get_my_tasks"
    assert second_call[-1]["role"] == "tool"
    assert "Fix login" in second_call[-1]["content"]
    assert respx.calls.last.request.headers["Authorization"].startswith("Bearer ")


@respx.mock
async def test_write_waits_for_confirmation_then_runs_once(client, chat):
    respx.get(f"{SPRING}/tasks/5").mock(
        return_value=httpx.Response(200, json={"id": 5, "title": "Docs", "status": "IN_PROGRESS"})
    )
    patch = respx.patch(f"{SPRING}/tasks/5/status").mock(
        return_value=httpx.Response(200, json={"id": 5, "status": "IN_REVIEW"})
    )
    llm = FakeLLM(call("update_task_status", task_id=5, status="IN_REVIEW"))
    conversation_id, response = await chat(llm, "Move 5 to review")

    events = parse_sse(response.text)
    confirm = next(e for e in events if e["type"] == "confirm")
    assert "from IN_PROGRESS to IN_REVIEW" in confirm["summary"]
    assert events[-1]["type"] == "done"
    assert not patch.called, "a write must never run before the user confirms"
    assert len(llm.calls) == 1, "the loop stops and waits for the user"

    detail = (await client.get(f"/conversations/{conversation_id}", headers=auth("emma"))).json()
    assert [a["id"] for a in detail["pending_actions"]] == [confirm["action_id"]]

    # Someone else cannot confirm it.
    other = await client.post(
        f"/actions/{confirm['action_id']}/confirm", headers=auth("mallory", "ADMIN")
    )
    assert other.status_code == 404

    ok = await client.post(f"/actions/{confirm['action_id']}/confirm", headers=auth("emma"))
    assert ok.status_code == 200
    assert ok.json()["status"] == "confirmed"
    assert patch.call_count == 1
    assert json.loads(patch.calls.last.request.content) == {"status": "IN_REVIEW"}

    again = await client.post(f"/actions/{confirm['action_id']}/confirm", headers=auth("emma"))
    assert again.status_code == 409
    assert patch.call_count == 1

    async with get_sessionmaker()() as session:
        [entry] = list(await session.scalars(select(AuditLog)))
    assert (entry.username, entry.action, entry.task_id, entry.status) == (
        "emma",
        "update_task_status",
        5,
        "success",
    )
    detail = (await client.get(f"/conversations/{conversation_id}", headers=auth("emma"))).json()
    assert detail["pending_actions"] == []
    assert detail["messages"][-1]["content"].startswith("Done: Move task #5")


@respx.mock
async def test_spring_refusal_on_confirm_is_audited_as_denied(client, chat):
    respx.get(f"{SPRING}/tasks/5").mock(
        return_value=httpx.Response(200, json={"id": 5, "title": "Docs", "status": "OPEN"})
    )
    respx.patch(f"{SPRING}/tasks/5/status").mock(
        return_value=httpx.Response(403, json={"error": "Employees cannot set status to DONE"})
    )
    _, response = await chat(FakeLLM(call("update_task_status", task_id=5, status="DONE")))
    action_id = next(e for e in parse_sse(response.text) if e["type"] == "confirm")["action_id"]

    result = (await client.post(f"/actions/{action_id}/confirm", headers=auth("emma"))).json()
    assert result["status"] == "failed"
    assert "Employees cannot set status to DONE" in result["message"]
    async with get_sessionmaker()() as session:
        [entry] = list(await session.scalars(select(AuditLog)))
    assert entry.status == "denied"


@respx.mock
async def test_reject_and_expiry(client, chat):
    respx.get(f"{SPRING}/tasks/5").mock(
        return_value=httpx.Response(200, json={"id": 5, "title": "Docs", "status": "OPEN"})
    )
    patch = respx.patch(f"{SPRING}/tasks/5/status")
    llm = FakeLLM(
        call("update_task_status", task_id=5, status="IN_PROGRESS"),
        call("update_task_status", task_id=5, status="IN_PROGRESS"),
    )
    conversation_id, first = await chat(llm)
    first_id = next(e for e in parse_sse(first.text) if e["type"] == "confirm")["action_id"]
    rejected = await client.post(f"/actions/{first_id}/reject", headers=auth("emma"))
    assert rejected.json()["status"] == "rejected"

    _, second = await chat(llm, "again", conversation_id=conversation_id)
    second_id = next(e for e in parse_sse(second.text) if e["type"] == "confirm")["action_id"]
    async with get_sessionmaker()() as session:
        await session.execute(
            update(PendingAction)
            .where(PendingAction.id == second_id)
            .values(created_at=datetime.now(UTC) - timedelta(hours=1))
        )
        await session.commit()
    expired = await client.post(f"/actions/{second_id}/confirm", headers=auth("emma"))
    assert expired.json()["status"] == "expired"
    assert not patch.called


async def test_llm_outage_becomes_error_event(chat):
    llm = FakeLLM(LLMUnavailableError("The AI model is busy right now."))
    _, response = await chat(llm)
    assert parse_sse(response.text) == [
        {"type": "error", "message": "The AI model is busy right now."}
    ]


async def test_step_limit_stops_runaway_tool_loops(chat):
    from staffy_copilot.config import get_settings

    steps = get_settings().llm_max_steps
    llm = FakeLLM(*[call("get_task", task_id="not-a-number") for _ in range(steps)])
    _, response = await chat(llm)
    events = parse_sse(response.text)
    assert len(llm.calls) == steps
    assert "step limit" in "".join(e.get("text", "") for e in events)


async def test_rate_limit(client, chat):
    app.state.rate_limiter.limit = 1
    try:
        conversation_id, first = await chat(FakeLLM(say("one")))
        assert first.status_code == 200
        _, second = await chat(FakeLLM(say("two")), conversation_id=conversation_id)
        assert second.status_code == 429
    finally:
        app.state.rate_limiter.limit = 30


async def test_daily_limit_applies_across_users(client, chat):
    app.state.daily_limiter.limit = 1
    try:
        _, first = await chat(FakeLLM(say("one")), headers=auth("emma"))
        assert first.status_code == 200
        _, second = await chat(FakeLLM(say("two")), headers=auth("bob", "MANAGER"))
        assert second.status_code == 429
        assert "today" in second.json()["detail"]
    finally:
        app.state.daily_limiter.limit = 500


async def test_cannot_chat_in_someone_elses_conversation(client, chat):
    conversation_id, _ = await chat(FakeLLM(say("mine")), headers=auth("emma"))
    _, response = await chat(
        FakeLLM(say("x")), headers=auth("bob", "MANAGER"), conversation_id=conversation_id
    )
    assert response.status_code == 404
