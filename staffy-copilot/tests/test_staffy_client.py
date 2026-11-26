import httpx
import pytest
import respx

from staffy_copilot.staffy_client import StaffyApiError, StaffyClient

BASE = "http://staffy.test"


@pytest.fixture
async def http():
    async with httpx.AsyncClient(base_url=BASE) as c:
        yield c


@respx.mock
async def test_forwards_the_users_own_token(http):
    route = respx.get(f"{BASE}/tasks/my-tasks").mock(
        return_value=httpx.Response(200, json={"content": [], "totalElements": 0})
    )
    await StaffyClient(http, "user-token").get_my_tasks()
    request = route.calls.last.request
    assert request.headers["Authorization"] == "Bearer user-token"
    assert request.url.params["size"] == "50"


@respx.mock
async def test_spring_forbidden_becomes_staffy_api_error(http):
    respx.get(f"{BASE}/tasks/7").mock(
        return_value=httpx.Response(
            403, json={"status": 403, "error": "Unauthorized to view this task."}
        )
    )
    with pytest.raises(StaffyApiError) as exc:
        await StaffyClient(http, "t").get_task(7)
    assert exc.value.status_code == 403
    assert exc.value.message == "Unauthorized to view this task."


@respx.mock
async def test_plain_text_error_body(http):
    respx.get(f"{BASE}/users/me").mock(return_value=httpx.Response(401, text="Invalid JWT Token"))
    with pytest.raises(StaffyApiError) as exc:
        await StaffyClient(http, "t").get_me()
    assert (exc.value.status_code, exc.value.message) == (401, "Invalid JWT Token")


@respx.mock
async def test_backend_down_is_503(http):
    respx.get(f"{BASE}/users/me").mock(side_effect=httpx.ConnectError("refused"))
    with pytest.raises(StaffyApiError) as exc:
        await StaffyClient(http, "t").get_me()
    assert exc.value.status_code == 503


@respx.mock
async def test_update_status_sends_json_body(http):
    route = respx.patch(f"{BASE}/tasks/3/status").mock(
        return_value=httpx.Response(200, json={"id": 3, "status": "IN_REVIEW"})
    )
    result = await StaffyClient(http, "t").update_task_status(3, "IN_REVIEW")
    assert result["status"] == "IN_REVIEW"
    assert route.calls.last.request.content == b'{"status":"IN_REVIEW"}'


async def test_update_status_rejects_unknown_status(http):
    with pytest.raises(StaffyApiError) as exc:
        await StaffyClient(http, "t").update_task_status(3, "CLOSED")
    assert exc.value.status_code == 400
