import uuid

from staffy_copilot import repository
from staffy_copilot.auth import CurrentUser
from staffy_copilot.db import get_sessionmaker
from tests.conftest import auth


async def test_health_reports_database_ok(client, db):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


async def test_conversation_lifecycle(client, db):
    alice = auth("alice")

    created = await client.post("/conversations", json={"title": "Sprint planning"}, headers=alice)
    assert created.status_code == 201
    conversation_id = created.json()["id"]

    for text in ("first", "second"):
        r = await client.post(
            f"/conversations/{conversation_id}/messages", json={"content": text}, headers=alice
        )
        assert r.status_code == 201
        assert r.json()["role"] == "user"

    detail = await client.get(f"/conversations/{conversation_id}", headers=alice)
    assert detail.status_code == 200
    assert detail.json()["title"] == "Sprint planning"
    assert [m["content"] for m in detail.json()["messages"]] == ["first", "second"]

    listed = await client.get("/conversations", headers=alice)
    assert [c["id"] for c in listed.json()] == [conversation_id]

    deleted = await client.delete(f"/conversations/{conversation_id}", headers=alice)
    assert deleted.status_code == 204
    gone = await client.get(f"/conversations/{conversation_id}", headers=alice)
    assert gone.status_code == 404


async def test_default_title(client, db):
    created = await client.post("/conversations", json={}, headers=auth())
    assert created.json()["title"] == "New conversation"


async def test_users_cannot_see_each_others_conversations(client, db):
    created = await client.post("/conversations", json={"title": "private"}, headers=auth("alice"))
    conversation_id = created.json()["id"]
    bob = auth("bob", "ADMIN")  # even an admin cannot read someone else's chat

    assert (await client.get("/conversations", headers=bob)).json() == []
    assert (await client.get(f"/conversations/{conversation_id}", headers=bob)).status_code == 404
    post = await client.post(
        f"/conversations/{conversation_id}/messages", json={"content": "hi"}, headers=bob
    )
    assert post.status_code == 404
    assert (
        await client.delete(f"/conversations/{conversation_id}", headers=bob)
    ).status_code == 404


async def test_unknown_conversation_is_404(client, db):
    response = await client.get(f"/conversations/{uuid.uuid4()}", headers=auth())
    assert response.status_code == 404


async def test_empty_message_is_rejected(client, db):
    created = await client.post("/conversations", json={}, headers=auth())
    r = await client.post(
        f"/conversations/{created.json()['id']}/messages", json={"content": ""}, headers=auth()
    )
    assert r.status_code == 422


async def test_audit_log_is_admin_only(client, db):
    async with get_sessionmaker()() as session:
        await repository.record_audit(
            session,
            CurrentUser("alice", "EMPLOYEE", "t"),
            "update_task_status",
            "success",
            task_id=42,
            request={"status": "IN_REVIEW"},
        )

    assert (await client.get("/audit-log", headers=auth("alice"))).status_code == 403
    assert (await client.get("/audit-log", headers=auth("mia", "MANAGER"))).status_code == 403

    response = await client.get("/audit-log", headers=auth("root", "ADMIN"))
    assert response.status_code == 200
    [entry] = response.json()
    assert entry["username"] == "alice"
    assert entry["task_id"] == 42
    assert entry["request"] == {"status": "IN_REVIEW"}
