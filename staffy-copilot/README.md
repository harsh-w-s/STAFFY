# staffy-copilot

AI copilot service for Staffy, built with Python 3.12 and FastAPI. See [ADR-0002](../docs/adr/0002-copilot-as-separate-fastapi-service.md) for why it is a separate service.

## How it works

- **No login of its own.** The React app sends the same JWT it got from the Spring backend. The copilot verifies it with the shared `JWT_SECRET` (raw secret bytes, same as Spring's `JwtService`; HS256/384/512 depending on secret length, as jjwt chooses) and reads the username and role from it.
- **Acts as the user, never as itself.** Calls to Staffy go through `StaffyClient`, which forwards the user's own token, so Spring enforces every permission. The copilot never touches Staffy's database.
- **Own database** (PostgreSQL, SQLAlchemy 2.0 async, Alembic migrations) with these tables:
  - `conversations`, owned by a username and visible only to that user
  - `messages`, which also stores tool data and LLM token usage
  - `audit_log`, with one row per action the copilot attempts for a user: who, what, which task, result and when
  - `pending_actions`, the writes the model proposed that are waiting for the user to confirm them

## API

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | Checks the database too. Returns 503 if the database is unreachable. |
| GET | `/me` | Username and role from the token |
| POST | `/conversations` | `{"title": "optional"}` |
| GET | `/conversations` | The caller's conversations, newest first |
| GET | `/conversations/{id}` | Includes messages |
| DELETE | `/conversations/{id}` | |
| POST | `/conversations/{id}/messages` | Stores a user message without calling the LLM |
| POST | `/conversations/{id}/chat` | `{"content": "..."}`. Streams the reply as Server-Sent Events (see below) |
| POST | `/actions/{id}/confirm` | Runs a proposed write through Spring, as the confirming user |
| POST | `/actions/{id}/reject` | Cancels a proposed write |
| GET | `/audit-log` | ADMIN only |

Every endpoint except `/health` needs `Authorization: Bearer <token from POST /users/login>`. Interactive docs are at `/docs`.

## Chat, tools and confirmation

`POST /conversations/{id}/chat` runs the agent loop (`agent.py`), which can make up to `LLM_MAX_STEPS` model calls per message:

1. The model gets a system prompt (who the user is, their role, today's date, the rules), the recent history and the tools for the user's role.
2. **Read tools** (`get_my_tasks`, `get_task`, `team_workload`, `stale_tasks`) run right away through Spring. Their results go back to the model.
3. **Write tools** (`update_task_status`, `create_task`) never run in the loop. They are checked (does the task exist, is the user allowed to see it, does the employee exist), stored as a `pending_actions` row, and sent to the browser as a confirmation card. The loop then stops.
4. Only `POST /actions/{id}/confirm` runs the write, using the confirming user's token, so Spring checks the permission again. An atomic `pending -> executing` update means a double-click runs it only once. Every outcome (success, denied, error, rejected) is written to `audit_log`.

Stream events, one JSON object per SSE `data:` line:

| type | fields |
|---|---|
| `token` | `text`: the next piece of the reply |
| `tool` | `name`, `label`: a tool is running (e.g. "Looking up your tasks") |
| `confirm` | `action_id`, `tool`, `summary`: show a Confirm/Cancel card |
| `done` | `input_tokens`, `output_tokens` |
| `error` | `message`: e.g. the LLM is busy or over its free quota |

The LLM is any OpenAI-compatible API, by default Gemini's free tier ([ADR-0004](../docs/adr/0004-llm-via-openai-compatible-api-gemini-free-tier.md)). A per-user limit (`CHAT_RATE_LIMIT_PER_HOUR`) protects the free quota.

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
   cp .env-sample .env   # set the DB password, JWT_SECRET (= the backend's) and LLM_API_KEY (free Gemini key from aistudio.google.com)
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
