# staffy-copilot

AI copilot service for Staffy, built with Python 3.12 and FastAPI. See [ADR-0002](../docs/adr/0002-copilot-as-separate-fastapi-service.md) for why it is a separate service.

## How it works

- **No login of its own.** The React app sends the same JWT it got from the Spring backend. The copilot verifies it with the shared `JWT_SECRET` (raw secret bytes, same as Spring's `JwtService`; HS256/384/512 depending on secret length, as jjwt chooses) and reads the username and role from it.
- **Acts as the user, never as itself.** Calls to Staffy go through `StaffyClient`, which forwards the user's own token, so Spring enforces every permission. The copilot never touches Staffy's database.
- **Own database** (PostgreSQL, SQLAlchemy 2.0 async, Alembic migrations) with three tables:
  - `conversations`, owned by a username and visible only to that user
  - `messages`, which also stores tool data and LLM token usage
  - `audit_log`, with one row per action the copilot attempts for a user: who, what, which task, result and when

## API

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | Checks the database too. Returns 503 if the database is unreachable. |
| GET | `/me` | Username and role from the token |
| POST | `/conversations` | `{"title": "optional"}` |
| GET | `/conversations` | The caller's conversations, newest first |
| GET | `/conversations/{id}` | Includes messages |
| DELETE | `/conversations/{id}` | |
| POST | `/conversations/{id}/messages` | Stores a user message (streaming chat arrives in M2) |
| GET | `/audit-log` | ADMIN only |

Every endpoint except `/health` needs `Authorization: Bearer <token from POST /users/login>`. Interactive docs are at `/docs`.

## Local setup

Prerequisites: [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 for you) and PostgreSQL.

1. Create a database user and two databases (run as the `postgres` superuser):
   ```sql
   CREATE ROLE staffy_copilot LOGIN PASSWORD 'choose-a-password';
   CREATE DATABASE staffy_copilot OWNER staffy_copilot;
   CREATE DATABASE staffy_copilot_test OWNER staffy_copilot;
   ```
2. Configure the service:
   ```bash
   cp .env-sample .env   # then set the DB password, and JWT_SECRET = the backend's JWT_SECRET
   ```
3. Install, migrate, run:
   ```bash
   uv sync
   uv run alembic upgrade head
   uv run uvicorn staffy_copilot.main:app --reload --port 8000
   ```
4. Try it: log in to the backend (`POST http://localhost:8080/users/login`), then
   `curl -H "Authorization: Bearer <token>" http://localhost:8000/me`.

## Development

```bash
uv run pytest            # tests; DB tests use TEST_DATABASE_URL and skip if it is unreachable
uv run ruff check .      # lint
uv run ruff format .     # format
uv run alembic revision --autogenerate -m "describe change"   # new migration after model changes
```

## Docker

```bash
docker build -t staffy-copilot .
docker run --env-file .env -p 8000:8000 staffy-copilot   # runs migrations, then the API
```
