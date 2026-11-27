import json
from datetime import date, timedelta

import httpx
import pytest
import respx

from staffy_copilot.staffy_client import StaffyClient
from staffy_copilot.tools import Proposal, ToolContext, run_tool, tools_for_role

BASE = "http://staffy.test"
TODAY = date.today()


def task(id, status="OPEN", days=3, assignee="Emma", updated_days_ago=0, **extra):
    updated = (TODAY - timedelta(days=updated_days_ago)).isoformat() + "T09:00:00"
    return {
        "id": id,
        "title": f"Task {id}",
        "description": "d",
        "status": status,
        "deadline": (TODAY + timedelta(days=days)).isoformat(),
        "assignedEmployeeName": assignee,
        "assignedByName": "Maya",
        "updatedAt": updated,
        **extra,
    }


def page(*tasks):
    return {"content": list(tasks), "totalElements": len(tasks)}


@pytest.fixture
async def ctx():
    async with httpx.AsyncClient(base_url=BASE) as http:
        yield lambda role="EMPLOYEE": ToolContext(StaffyClient(http, "tok"), role)


def test_employees_are_not_offered_manager_tools():
    names = {t["function"]["name"] for t in tools_for_role("EMPLOYEE")}
    assert names == {"get_my_tasks", "get_task", "update_task_status"}
    manager = {t["function"]["name"] for t in tools_for_role("MANAGER")}
    assert {"team_workload", "stale_tasks", "create_task"} <= manager


@respx.mock
async def test_get_my_tasks_hides_closed_and_flags_overdue(ctx):
    respx.get(f"{BASE}/tasks/my-tasks").mock(
        return_value=httpx.Response(200, json=page(task(1, days=-2), task(2, "DONE"), task(3)))
    )
    result = await run_tool(ctx(), "get_my_tasks", "{}")
    assert [t["id"] for t in result["tasks"]] == [1, 3]
    assert result["tasks"][0]["overdue"] is True
    assert result["tasks"][0]["days_until_deadline"] == -2


@respx.mock
async def test_team_workload_counts_open_and_overdue_and_includes_idle_people(ctx):
    respx.get(f"{BASE}/tasks").mock(
        return_value=httpx.Response(
            200,
            json=page(
                task(1, assignee="Emma", days=-1),
                task(2, "IN_PROGRESS", assignee="Emma"),
                task(3, assignee="Leo"),
                task(4, "DONE", assignee="Leo"),
            ),
        )
    )
    respx.get(f"{BASE}/users/team").mock(
        return_value=httpx.Response(200, json={"content": [{"name": "Emma"}, {"name": "Zoe"}]})
    )
    result = await run_tool(ctx("MANAGER"), "team_workload", "{}")
    people = {p["name"]: p for p in result["people"]}
    assert people["Emma"]["open"] == 2 and people["Emma"]["overdue"] == 1
    assert people["Leo"]["open"] == 1
    assert people["Zoe"]["open"] == 0
    assert result["people"][0]["name"] == "Emma"


@respx.mock
async def test_stale_tasks_uses_updated_at(ctx):
    respx.get(f"{BASE}/tasks").mock(
        return_value=httpx.Response(
            200,
            json=page(
                task(1, updated_days_ago=10),
                task(2, updated_days_ago=1),
                task(3, "DONE", updated_days_ago=30),
                task(4, updatedAt=None),
            ),
        )
    )
    result = await run_tool(ctx("MANAGER"), "stale_tasks", json.dumps({"days": 7}))
    assert [t["id"] for t in result["tasks"]] == [1, 4]


@respx.mock
async def test_permission_denied_comes_back_as_data(ctx):
    respx.get(f"{BASE}/tasks/9").mock(
        return_value=httpx.Response(403, json={"error": "Unauthorized to view this task."})
    )
    result = await run_tool(ctx(), "get_task", '{"task_id": 9}')
    assert result["permission_denied"] is True
    assert "Unauthorized" in result["error"]


@respx.mock
async def test_update_status_only_proposes_never_writes(ctx):
    respx.get(f"{BASE}/tasks/5").mock(return_value=httpx.Response(200, json=task(5)))
    patch = respx.patch(f"{BASE}/tasks/5/status")
    result = await run_tool(ctx(), "update_task_status", '{"task_id": 5, "status": "in_progress"}')
    assert isinstance(result, Proposal)
    assert result.args == {"task_id": 5, "status": "IN_PROGRESS"}
    assert "from OPEN to IN_PROGRESS" in result.summary
    assert not patch.called


@respx.mock
async def test_create_task_resolves_assignee_by_name(ctx):
    respx.get(f"{BASE}/users/employees").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"id": 11, "name": "Emma Stone", "username": "emma"},
                {"id": 12, "name": "Leo King", "username": "leo"},
            ],
        )
    )
    post = respx.post(f"{BASE}/tasks")
    args = {
        "title": "Write docs",
        "description": "API docs",
        "deadline": (TODAY + timedelta(days=5)).isoformat(),
        "assignee": "emma",
    }
    result = await run_tool(ctx("MANAGER"), "create_task", json.dumps(args))
    assert isinstance(result, Proposal)
    assert result.args["assigned_employee_id"] == 11
    assert not post.called

    args["assignee"] = "nobody"
    error = await run_tool(ctx("MANAGER"), "create_task", json.dumps(args))
    assert "No employee matches" in error["error"]


async def test_create_task_rejects_past_deadline(ctx):
    args = {"title": "x", "description": "y", "deadline": TODAY.isoformat(), "assignee": "e"}
    result = await run_tool(ctx("MANAGER"), "create_task", json.dumps(args))
    assert "future" in result["error"]


async def test_bad_json_arguments(ctx):
    result = await run_tool(ctx(), "get_task", "{not json")
    assert "valid JSON" in result["error"]
