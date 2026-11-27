"""Tools the model can call. Every one goes through Spring with the user's own token.

Read tools return data straight away. Write tools never run here: they return a
`Proposal`, which the agent stores as a pending action that only runs after the user
clicks Confirm (see `execute_action`).
"""

import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from staffy_copilot.staffy_client import TASK_STATUSES, StaffyApiError, StaffyClient

CLOSED_STATUSES = {"RESOLVED", "DONE"}
MANAGER_ROLES = {"MANAGER", "ADMIN"}
MAX_TASKS = 200


class ToolInputError(Exception):
    """The model passed invalid arguments; the message is shown back to the model."""


@dataclass
class ToolContext:
    client: StaffyClient
    role: str


@dataclass
class Proposal:
    """A write the user must confirm before it runs."""

    tool: str
    args: dict[str, Any]
    summary: str


# --- Schemas -------------------------------------------------------------------------


def _fn(name: str, description: str, properties: dict, required: list[str]) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required},
        },
    }


TASK_ID = {"type": "integer", "description": "Numeric task id, e.g. 42"}

TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    "get_my_tasks": _fn(
        "get_my_tasks",
        "List tasks assigned to the current user, with status, deadline and days left.",
        {
            "include_closed": {
                "type": "boolean",
                "description": "Also include RESOLVED and DONE tasks. Default false.",
            }
        },
        [],
    ),
    "get_task": _fn(
        "get_task",
        "Get one task's full details and its latest comments.",
        {"task_id": TASK_ID},
        ["task_id"],
    ),
    "team_workload": _fn(
        "team_workload",
        "Open (not RESOLVED/DONE) and overdue task counts per person, for the tasks the "
        "current manager assigned (all tasks for an admin). Use for 'who is overloaded?'.",
        {},
        [],
    ),
    "stale_tasks": _fn(
        "stale_tasks",
        "Open tasks whose last change was at least `days` days ago. Use for 'what is stuck?'.",
        {"days": {"type": "integer", "description": "Minimum days without change. Default 7."}},
        [],
    ),
    "update_task_status": _fn(
        "update_task_status",
        "Change a task's status. The user is shown a confirmation card; nothing changes "
        "until they confirm.",
        {"task_id": TASK_ID, "status": {"type": "string", "enum": list(TASK_STATUSES)}},
        ["task_id", "status"],
    ),
    "create_task": _fn(
        "create_task",
        "Create a task and assign it to an employee. The user is shown a confirmation card; "
        "nothing is created until they confirm.",
        {
            "title": {"type": "string"},
            "description": {"type": "string"},
            "deadline": {"type": "string", "description": "Due date, YYYY-MM-DD, in the future"},
            "assignee": {"type": "string", "description": "Employee's name or username"},
        },
        ["title", "description", "deadline", "assignee"],
    ),
}


def tools_for_role(role: str) -> list[dict[str, Any]]:
    """Offer only tools that make sense for the role. Spring still enforces permissions."""
    names = ["get_my_tasks", "get_task", "update_task_status"]
    if role in MANAGER_ROLES:
        names += ["team_workload", "stale_tasks", "create_task"]
    return [TOOL_SCHEMAS[n] for n in names]


# --- Helpers -------------------------------------------------------------------------


def _today() -> date:
    return date.today()


def _compact(task: dict[str, Any], today: date) -> dict[str, Any]:
    out = {
        "id": task.get("id"),
        "title": task.get("title"),
        "status": task.get("status"),
        "deadline": task.get("deadline"),
        "assignee": task.get("assignedEmployeeName"),
        "assigned_by": task.get("assignedByName"),
    }
    if task.get("deadline"):
        days_left = (date.fromisoformat(task["deadline"]) - today).days
        out["days_until_deadline"] = days_left
        out["overdue"] = days_left < 0 and task.get("status") not in CLOSED_STATUSES
    if task.get("updatedAt"):
        out["last_updated"] = task["updatedAt"][:10]
    return out


def _parse_args(raw: str) -> dict[str, Any]:
    try:
        args = json.loads(raw or "{}")
    except json.JSONDecodeError as exc:
        raise ToolInputError("Arguments were not valid JSON.") from exc
    if not isinstance(args, dict):
        raise ToolInputError("Arguments must be a JSON object.")
    return args


def _int_arg(args: dict[str, Any], name: str) -> int:
    try:
        return int(args[name])
    except (KeyError, TypeError, ValueError) as exc:
        raise ToolInputError(f"`{name}` must be an integer.") from exc


async def _managed_tasks(client: StaffyClient) -> list[dict[str, Any]]:
    page = await client.get_created_tasks(size=MAX_TASKS)
    return page.get("content", [])


# --- Read tools ----------------------------------------------------------------------


async def get_my_tasks(ctx: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
    today = _today()
    page = await ctx.client.get_my_tasks(size=MAX_TASKS)
    tasks = page.get("content", [])
    if not args.get("include_closed"):
        tasks = [t for t in tasks if t.get("status") not in CLOSED_STATUSES]
    return {
        "today": today.isoformat(),
        "count": len(tasks),
        "tasks": [_compact(t, today) for t in tasks],
    }


async def get_task(ctx: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
    task_id = _int_arg(args, "task_id")
    task = await ctx.client.get_task(task_id)
    result = _compact(task, _today()) | {"description": task.get("description")}
    try:
        comments = await ctx.client.get_task_comments(task_id)
        result["comments"] = [
            {"by": c.get("username"), "text": c.get("content"), "at": c.get("createdAt")}
            for c in (comments or [])[-10:]
        ]
    except StaffyApiError:
        pass  # comments are optional context
    return result


async def team_workload(ctx: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
    today = _today()
    people: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"open": 0, "overdue": 0, "in_progress": 0, "in_review": 0, "tasks": []}
    )
    for task in await _managed_tasks(ctx.client):
        if task.get("status") in CLOSED_STATUSES:
            continue
        c = _compact(task, today)
        p = people[c["assignee"] or "Unassigned"]
        p["open"] += 1
        p["overdue"] += int(bool(c.get("overdue")))
        p["in_progress"] += int(c["status"] == "IN_PROGRESS")
        p["in_review"] += int(c["status"] == "IN_REVIEW")
        p["tasks"].append({k: c.get(k) for k in ("id", "title", "status", "deadline")})

    # Include people with no open tasks so "who has capacity?" is answerable:
    # a manager's own reports, or every employee for an admin.
    try:
        if ctx.role == "MANAGER":
            members = (await ctx.client.get_team(size=MAX_TASKS)).get("content", [])
        else:
            members = await ctx.client.get_employees()
        for member in members:
            people[member.get("name")]  # noqa: B018 - creates an empty entry
    except StaffyApiError:
        pass

    ranked = sorted(people.items(), key=lambda kv: (-kv[1]["open"], -kv[1]["overdue"]))
    return {"today": today.isoformat(), "people": [{"name": n, **v} for n, v in ranked]}


async def stale_tasks(ctx: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
    try:
        days = int(args.get("days") or 7)
    except (TypeError, ValueError) as exc:
        raise ToolInputError("`days` must be an integer.") from exc
    if days < 1:
        raise ToolInputError("`days` must be at least 1.")
    today = _today()
    cutoff = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=days)
    stale = []
    for task in await _managed_tasks(ctx.client):
        if task.get("status") in CLOSED_STATUSES:
            continue
        updated = task.get("updatedAt")
        if updated is None or datetime.fromisoformat(updated[:19]) <= cutoff:
            c = _compact(task, today)
            if updated is None:
                c["last_updated"] = "unknown (no change recorded)"
            stale.append(c)
    return {"today": today.isoformat(), "days": days, "count": len(stale), "tasks": stale}


# --- Write tools (proposals only) ----------------------------------------------------


async def propose_update_task_status(ctx: ToolContext, args: dict[str, Any]) -> Proposal:
    task_id = _int_arg(args, "task_id")
    status = str(args.get("status", "")).upper()
    if status not in TASK_STATUSES:
        raise ToolInputError(f"`status` must be one of {', '.join(TASK_STATUSES)}.")
    task = await ctx.client.get_task(task_id)  # fails early (403/404) if the user can't see it
    if task.get("status") == status:
        raise ToolInputError(f"Task #{task_id} is already {status}.")
    return Proposal(
        tool="update_task_status",
        args={"task_id": task_id, "status": status},
        summary=f'Move task #{task_id} "{task.get("title")}" from {task.get("status")} to {status}',
    )


async def propose_create_task(ctx: ToolContext, args: dict[str, Any]) -> Proposal:
    title = str(args.get("title", "")).strip()
    description = str(args.get("description", "")).strip() or title
    if not title:
        raise ToolInputError("`title` is required.")
    try:
        deadline = date.fromisoformat(str(args.get("deadline")))
    except ValueError as exc:
        raise ToolInputError("`deadline` must be a date in YYYY-MM-DD format.") from exc
    if deadline <= _today():
        raise ToolInputError("`deadline` must be in the future.")

    wanted = str(args.get("assignee", "")).strip().lower()
    employees = await ctx.client.get_employees()
    exact = [
        e
        for e in employees
        if wanted in {str(e.get("username", "")).lower(), str(e.get("name", "")).lower()}
    ]
    matches = exact or [e for e in employees if wanted and wanted in str(e.get("name", "")).lower()]
    if not wanted or len(matches) != 1:
        names = ", ".join(sorted(str(e.get("name")) for e in employees)[:30])
        problem = "Several employees match" if len(matches) > 1 else "No employee matches"
        raise ToolInputError(f'{problem} "{args.get("assignee")}". Employees: {names}.')
    employee = matches[0]

    return Proposal(
        tool="create_task",
        args={
            "title": title,
            "description": description,
            "deadline": deadline.isoformat(),
            "assigned_employee_id": employee["id"],
            "assignee_name": employee.get("name"),
        },
        summary=f'Create task "{title}" for {employee.get("name")}, due {deadline.isoformat()}',
    )


READ_TOOLS = {
    "get_my_tasks": get_my_tasks,
    "get_task": get_task,
    "team_workload": team_workload,
    "stale_tasks": stale_tasks,
}
PROPOSERS = {
    "update_task_status": propose_update_task_status,
    "create_task": propose_create_task,
}


async def run_tool(ctx: ToolContext, name: str, raw_args: str) -> dict[str, Any] | Proposal:
    """Run a read tool or build a proposal. Errors come back as data the model can explain."""
    try:
        args = _parse_args(raw_args)
        if name in READ_TOOLS:
            return await READ_TOOLS[name](ctx, args)
        if name in PROPOSERS:
            return await PROPOSERS[name](ctx, args)
        return {"error": f"Unknown tool {name!r}."}
    except ToolInputError as exc:
        return {"error": str(exc)}
    except StaffyApiError as exc:
        if exc.status_code in (401, 403):
            return {"error": f"Not permitted: {exc.message}", "permission_denied": True}
        if exc.status_code == 404:
            return {"error": f"Not found: {exc.message}"}
        return {"error": f"Staffy error ({exc.status_code}): {exc.message}"}


async def execute_action(client: StaffyClient, tool: str, args: dict[str, Any]) -> dict[str, Any]:
    """Run a confirmed write through Spring. Raises StaffyApiError if Spring refuses."""
    if tool == "update_task_status":
        return await client.update_task_status(args["task_id"], args["status"])
    if tool == "create_task":
        return await client.create_task(
            title=args["title"],
            description=args["description"],
            deadline=args["deadline"],
            assigned_employee_id=args["assigned_employee_id"],
        )
    raise ValueError(f"Unknown write tool {tool!r}")
