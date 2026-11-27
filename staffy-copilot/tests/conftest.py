import asyncio
import os
import time
from pathlib import Path

import httpx
import jwt
import pytest
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
TEST_SECRET = "test-secret-" + "x" * 52  # 64 bytes: long enough for HS512 without warnings
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL") or dotenv_values(ROOT / ".env").get(
    "TEST_DATABASE_URL"
)

# Configure the app before it is imported. Real env vars beat the .env file.
os.environ["JWT_SECRET"] = TEST_SECRET
os.environ["DATABASE_URL"] = TEST_DATABASE_URL or "postgresql+asyncpg://none:none@127.0.0.1:1/none"
os.environ["STAFFY_API_URL"] = "http://staffy.test"

from staffy_copilot.main import app  # noqa: E402


def make_token(
    username: str = "alice",
    role: str = "EMPLOYEE",
    *,
    secret: str = TEST_SECRET,
    expires_in: int = 3600,
    algorithm: str = "HS256",
    **extra,
) -> str:
    """Mint a token shaped like the ones Spring's JwtService issues."""
    now = int(time.time())
    claims = {"sub": username, "role": role, "iat": now, "exp": now + expires_in, **extra}
    return jwt.encode(claims, secret.encode("utf-8"), algorithm=algorithm)


def auth(username: str = "alice", role: str = "EMPLOYEE") -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token(username, role)}"}


@pytest.fixture
async def client():
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c,
    ):
        yield c


@pytest.fixture(scope="session")
async def migrated_db():
    """Run the real Alembic migrations against the test database, once per test run."""
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL not set")

    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(TEST_DATABASE_URL)
    try:
        async with engine.connect():
            pass
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"Test database unreachable: {exc}")
    finally:
        await engine.dispose()

    from alembic import command
    from alembic.config import Config

    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.attributes["database_url"] = TEST_DATABASE_URL
    cfg.attributes["configure_logger"] = False
    await asyncio.to_thread(command.downgrade, cfg, "base")
    await asyncio.to_thread(command.upgrade, cfg, "head")


@pytest.fixture
async def db(migrated_db):
    """Empty tables before each DB test."""
    from sqlalchemy import text

    from staffy_copilot.db import get_engine

    async with get_engine().begin() as conn:
        await conn.execute(
            text("TRUNCATE audit_log, pending_actions, messages, conversations RESTART IDENTITY")
        )
