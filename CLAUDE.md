# CLAUDE.md — Staffy

Read this first in every session. It is the handover for this project.

## How to work in this repo

- **Plan, get approval, then build.** For each piece of work, give a short plan (what changes, which files, any decisions needed). Once the owner approves, implement it fully yourself — don't hand coding tasks back.
- **Ask only for real decisions** (architecture, anything hard to undo, anything needing an account, key or payment). Otherwise make sensible choices and note them.
- **Speed matters.** Current goal: a hosted, polished, demo-ready v1 within about a day. Prefer the simplest thing that works; don't gold-plate.
- After each milestone, give a short plain-language summary of what was built and how it works, so the owner can explain it in interviews.

## What Staffy is

An internal work-management platform (users, roles, Jira-like task tracking), being extended with an **AI copilot** that answers questions about a user's work and acts on tasks within that user's permissions.

- Requirements: [`docs/PRD.md`](docs/PRD.md)
- Engineering notes for the owner (how it works, decisions, bugs, security, limits, interview Q&A): [`docs/notes/`](docs/notes/)
- Decisions: [`docs/adr/`](docs/adr/) — copy `template.md` for every new decision

## Repo layout (monorepo — ADR-0003)

```
staffy-backend/    Spring Boot 3.5, Java 17, Spring Security + JWT (jjwt 0.12.5), JPA, MySQL
staffy-frontend/   React + Vite, React Router, Axios, Tailwind (stays React — ADR-0001)
staffy-copilot/    FastAPI AI service (Python 3.12, uv, SQLAlchemy async, Alembic, Postgres) — foundation built
docs/              PRD, ADRs
infra/             docker-compose.yml + .env-sample for the whole stack (later AWS/K8s)
.github/           PR template; CI workflows later
```

## Facts about the existing backend (verified)

- **Roles:** `ADMIN`, `HR`, `MANAGER`, `EMPLOYEE` (note: `HR` exists in code but is not yet covered in the PRD — ask Harsh what HR can do).
- **Task statuses:** `OPEN`, `IN_PROGRESS`, `IN_REVIEW`, `RESOLVED`, `DONE` (the old README mentions `CLOSED`; the code does not have it).
- **Task fields:** id, title, description, status, deadline, completedAt, assignedEmployee, assignedBy. **No priority field.**
- **User fields:** id, name, email, username, password, role, manager (self-reference = team structure).
- **JWT** (`service/JwtService.java`): HMAC via `Keys.hmacShaKeyFor(secretKey.getBytes())` — the raw UTF-8 bytes of `jwt.secret`, not Base64-decoded. jjwt picks the algorithm from the key length (32–47 bytes → HS256, 48–63 → HS384, 64+ → HS512; the current local secret gives HS512). Subject = `username`, claim `role`, expiry 1 hour. The copilot must validate tokens the same way.
- **Endpoints:**
  - Users: `POST /users/login`, `POST /users/logout`, `GET /users/me`, `GET /users`, `GET /users/{id}`, `GET /users/employees`, `GET /users/team`, `POST /users`
  - Tasks: `GET /tasks`, `GET /tasks/my-tasks`, `GET /tasks/{taskId}`, `POST /tasks`, `PATCH /tasks/{taskId}/status`
  - Comments: `GET /tasks/{taskId}/comments`, `POST /tasks/{taskId}/comments`
  - Dashboards: `GET /dashboard/admin`, `/dashboard/manager`, `/dashboard/employee`
- **Known problems (fix in M0):**
  - Schema managed by `ddl-auto=update` (no migrations); MySQL, not Postgres.
  - No real tests (only the default `AppApplicationTests`).
  - `application.properties` has a comment containing an old JWT-secret-looking string — remove it. Production must use a newly generated `JWT_SECRET`, never the old one (it is in git history).

## Current status (as of 2026-11-27)

- Planning done: PRD v0.3, ADR-0001 to ADR-0004.
- Priority steps 1–2 done and verified end to end in the browser (2026-11-27): copilot service (JWT auth, Spring client, Postgres + Alembic), SSE chat agent loop with the 6 tools, confirm/reject flow for writes with audit log, per-user rate limit, and the React chat panel (`staffy-frontend/src/components/copilot/`). Spring `Task` now has `updatedAt` (Hibernate `@UpdateTimestamp`); `TaskResponse` includes `assignedEmployeeId` and `updatedAt`. See `staffy-copilot/README.md`.
- Priority step 3 done (2026-12-06): `infra/docker-compose.yml` runs mysql, postgres, backend, copilot and frontend; verified end to end through Nginx. The frontend image's Nginx serves the app and proxies `/api` → Spring and `/copilot` → copilot (SSE unbuffered), so the browser sees one origin. Frontend reads `VITE_API_URL` / `VITE_COPILOT_URL`; Spring CORS comes from `CORS_ALLOWED_ORIGINS`. App at http://localhost:3000. With demo mode on, the Docker MySQL is seeded on first start.
- Priority step 4 done (2026-12-06): demo mode in Spring (`com.staffy.app.demo`). With `DEMO_ENABLED=true` it seeds 1 admin, 2 managers, 5 employees, 25 tasks into an empty DB; `/demo/accounts` + `/demo/login` power one-click "Try as …" buttons on the login page; `DEMO_RESET_CRON` wipes and re-seeds (compose default 03:00 UTC). Demo accounts: `admin`, `priya_manager`, `aarav` (+ `rahul_manager`, `neha`, `rohan`, `sara`, `vikram`), password = `DEMO_PASSWORD`. Also fixed: manager dashboard counted 0 tasks (bad Spring Data method name); managers can only assign tasks to their own team; `POST /users` no longer requires a manager for admins/managers.
- Priority step 5 in progress (2026-12-07): no credit card, so the public demo goes on **Hugging Face Spaces** (ADR-0006, supersedes ADR-0005). `infra/hf/Dockerfile` is an all-in-one image (MySQL, Postgres, Spring, copilot, Nginx under supervisord, port 7860, data in /tmp, reset on restart); the Space holds only that Dockerfile + `infra/hf/README.md` and clones GitHub `main` at build time. Only Space secret needed: `LLM_API_KEY` (`PUBLIC_URL` comes from `SPACE_HOST`). Tested locally. The Oracle VM + Caddy setup (`docker-compose.prod.yml`, `new-env.sh`) stays as option B in `infra/DEPLOY.md`. Limits: Nginx per-IP (chat 6/min, login 10/min), copilot per-user hourly + `CHAT_DAILY_LIMIT` (500/day). Owner still has to create the Space.
- Dev machine notes: Docker Desktop's disk lives on D: (`D:\docker_disk_image_location`) because C: ran out of space; the system `python` command was removed, so use `staffy-copilot/.venv/Scripts/python.exe` or `uv run`. Java/JDK is also gone from this machine: build the backend with Docker (`docker compose up -d --build backend` in `infra/`).
- LLM provider: Google Gemini free tier (no budget for paid API credit), called through its OpenAI-compatible API so the provider can be swapped via env vars. Verified 2026-11-27: `gemini-3.5-flash-lite` works with tool calling (~2s); `gemini-3.8-flash` / `gemini-flash-latest` returned 503 "high demand" on the free tier; `gemini-2.5-flash` is closed to new keys.
- Backend secrets now come from environment variables, loaded from `staffy-backend/.env` (gitignored) via `spring.config.import`; `staffy-backend/.env-sample` is the committed template. Run the backend with `staffy-backend/` as the working directory.
- Run `git status` at the start of each session.

## Current priority: demo-ready v1 in ~1 day

In this order:
1. **Copilot service** (`staffy-copilot/`, FastAPI): own Postgres DB (SQLAlchemy 2.0 + Alembic) for conversations, messages and an audit log; validates the Spring JWT; calls Spring APIs with the user's own token.
2. **Chat + tools:** streaming chat (SSE) and a chat panel in the React frontend. Tools: `get_my_tasks`, `get_task`, `team_workload`, `stale_tasks` (read), `update_task_status` and `create_task` (write — **must ask the user to confirm first**). Permissions are enforced by Spring, never bypassed.
3. **Docker Compose** for the whole stack (frontend, backend, copilot, databases) with `.env-sample` files for every service.
4. **Seed data + demo accounts** (one per role) so a visitor can log in and try the copilot immediately.
5. **Hosting:** guide the owner step by step (provider choice, env vars, domain/HTTPS). Public demo must have an LLM spending cap and basic rate limiting.
6. **Presentation:** polished root README (live link and demo logins at the top, copilot GIF/screenshots, architecture diagram, features, tech stack, local setup), GitHub repo description/topics.

**Hygiene before anything is public:** no secrets in tracked files (including comments), remove leftover/boilerplate files, every service has a `.env-sample`.

Deferred until after v1: Flyway/Postgres migration of the Spring backend, full test suite, attendance, CRM, RAG, evals, AWS, Kubernetes.

## Working conventions

- **Branches:** personal project — work directly on `main`. No `develop` branch, no staging, no branch-protection rules. Don't suggest otherwise.
- **Commits:** Conventional Commits with scope, e.g. `feat(copilot): add JWT auth dependency`, `fix(backend): …`, `docs: …`. Small, logical commits.
- **Secrets:** never in git. Use `.env` (gitignored) and commit a `.env-sample` template.
- **Decisions:** anything architectural gets an ADR in `docs/adr/` (next number: 0007).
- **Docs stay current:** update the PRD/ADRs/README in the same commit when behaviour or decisions change.
- **Engineering notes (`docs/notes/`):** the owner uses these to prepare for interviews. Whenever a bug, challenge, design decision, security point or limitation comes up, add or update an entry in the matching file in the same commit. Keep entries short and plain-English (what → why → fix/trade-off → lesson); no walls of text.

## Open questions (ask the owner when relevant)

1. ~~LLM provider~~ — decided: Gemini free tier (see Current status).
2. ~~Hosting~~ — decided: Hugging Face Spaces (ADR-0006); Oracle (ADR-0005) kept as a backup.
3. Should tasks get a `priority` field (helps "what should I work on today?")?
4. What can the `HR` role do, and should the copilot treat it like ADMIN, MANAGER or EMPLOYEE?
