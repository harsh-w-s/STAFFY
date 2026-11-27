"""Client for the Spring backend.

Every call carries the logged-in user's own JWT, so Spring decides what the user may see
or change. The copilot never reads or writes Staffy's database directly.
"""

from typing import Annotated, Any

import httpx
from fastapi import Depends, Request

from staffy_copilot.auth import CurrentUserDep

TASK_STATUSES = ("OPEN", "IN_PROGRESS", "IN_REVIEW", "RESOLVED", "DONE")


class StaffyApiError(Exception):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def _error_message(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return response.text.strip() or response.reason_phrase
    if isinstance(body, dict):
        for key in ("error", "message", "detail"):
            if body.get(key):
                return str(body[key])
    return response.reason_phrase


class StaffyClient:
    def __init__(self, http: httpx.AsyncClient, token: str):
        self._http = http
        self._headers = {"Authorization": f"Bearer {token}"}

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = await self._http.request(method, path, headers=self._headers, **kwargs)
        except httpx.HTTPError as exc:
            raise StaffyApiError(503, "Staffy backend is unavailable") from exc
        if response.is_error:
            raise StaffyApiError(response.status_code, _error_message(response))
        return response.json() if response.content else None

    # Users
    async def get_me(self) -> dict[str, Any]:
        return await self._request("GET", "/users/me")

    async def get_team(self, page: int = 0, size: int = 100) -> dict[str, Any]:
        """The current manager's direct reports (MANAGER only, paginated)."""
        return await self._request("GET", "/users/team", params={"page": page, "size": size})

    async def get_employees(self) -> list[dict[str, Any]]:
        """All users with the EMPLOYEE role (ADMIN and MANAGER only)."""
        return await self._request("GET", "/users/employees")

    # Tasks
    async def get_my_tasks(self, page: int = 0, size: int = 50) -> dict[str, Any]:
        return await self._request("GET", "/tasks/my-tasks", params={"page": page, "size": size})

    async def get_created_tasks(self, page: int = 0, size: int = 50) -> dict[str, Any]:
        """Tasks the manager created (all tasks for an admin)."""
        return await self._request("GET", "/tasks", params={"page": page, "size": size})

    async def get_task(self, task_id: int) -> dict[str, Any]:
        return await self._request("GET", f"/tasks/{task_id}")

    async def get_task_comments(self, task_id: int) -> list[dict[str, Any]]:
        return await self._request("GET", f"/tasks/{task_id}/comments")

    async def update_task_status(self, task_id: int, status: str) -> dict[str, Any]:
        if status not in TASK_STATUSES:
            raise StaffyApiError(400, f"Unknown status {status!r}")
        return await self._request("PATCH", f"/tasks/{task_id}/status", json={"status": status})

    async def create_task(
        self, title: str, description: str, deadline: str, assigned_employee_id: int
    ) -> dict[str, Any]:
        payload = {
            "title": title,
            "description": description,
            "deadline": deadline,  # ISO date, must be in the future
            "assignedEmployeeId": assigned_employee_id,
        }
        return await self._request("POST", "/tasks", json=payload)


def get_staffy_client(request: Request, user: CurrentUserDep) -> StaffyClient:
    return StaffyClient(request.app.state.staffy_http, user.token)


StaffyClientDep = Annotated[StaffyClient, Depends(get_staffy_client)]
