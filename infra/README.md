# infra

Runs the whole Staffy stack with Docker Compose.

## Run it

Prerequisite: [Docker Desktop](https://www.docker.com/products/docker-desktop/), running.

```bash
cd infra
cp .env-sample .env        # fill in passwords, a NEW JWT_SECRET (64+ chars) and LLM_API_KEY
docker compose up -d --build
```

Open **http://localhost:3000**.

```bash
docker compose ps                 # status
docker compose logs -f copilot    # follow one service's logs
docker compose down               # stop (data is kept)
docker compose down -v            # stop and DELETE all data
```

## What runs

| Service | What it is | Reachable from the browser |
|---|---|---|
| `frontend` | Nginx serving the React build | `http://localhost:3000/` |
| `backend` | Spring Boot | via `/api/…` (Nginx proxy) |
| `copilot` | FastAPI copilot | via `/copilot/…` (Nginx proxy, streaming enabled) |
| `mysql` | MySQL 8.4 for the backend | not exposed |
| `postgres` | Postgres 16 for the copilot | not exposed |

The browser only ever talks to **one address** (Nginx), so there is no cross-origin (CORS) setup to get wrong. The databases are not published to the host.

## Production

- **Public demo:** Hugging Face Spaces, one all-in-one container: [`hf/`](hf/).
- **Own server:** `docker-compose.prod.yml` adds Caddy in front for HTTPS.

Step-by-step guides for both: **[DEPLOY.md](DEPLOY.md)**.

## Demo mode

With `DEMO_ENABLED=true` (the default in `.env-sample`), the backend seeds a sample company into an **empty** database and the login page shows **Try as Employee / Manager / Admin** buttons.

| Role | Username | Team |
|---|---|---|
| Admin | `admin` | everyone |
| Manager | `priya_manager` | `aarav`, `neha`, `rohan` |
| Manager | `rahul_manager` | `sara`, `vikram` |
| Employee | `aarav` (and the 4 others above) | |

All demo accounts use `DEMO_PASSWORD`. `DEMO_RESET_CRON` (default 03:00 UTC daily) **wipes all data** and seeds it again. Only use demo mode for a throwaway demo database.

## Startup order
- MySQL and Postgres have health checks.
- The backend waits for MySQL, and the copilot waits for Postgres.
- The copilot runs its Alembic migrations when it starts.
- The backend creates its tables with Hibernate (`ddl-auto=update`).
