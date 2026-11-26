# CLAUDE.md — Staffy

Read this first in every session. It is the handover for this project.

## Who you're working with

Harsh is the owner and only developer. He is a Java/Spring backend developer moving into AI engineering, and Staffy is his main portfolio project for AI engineer job applications.

**How to work with him (important):**
- **He is learning, not just shipping.** He wants to understand every step and learn professional software engineering practices along the way.
- **Learn → build, just in time.** Before a new concept or tool (Alembic, SSE, tool calling…), explain the *one* concept needed for the current task in simple language, with an analogy and a short example, then build it. Don't front-load a whole course.
- **He makes the decisions.** Propose options with trade-offs and a recommendation; wait for his choice on anything architectural or hard to undo.
- **He writes the core pieces himself** (data models, the agent loop). For those, guide and review rather than writing everything. Boilerplate and config you can write, but explain what each part does.
- Use Java/Spring analogies — he knows that world well (SQLAlchemy ≈ Hibernate, Alembic ≈ Flyway, Pydantic ≈ DTOs + Bean Validation, `Depends()` ≈ Spring DI, pytest ≈ JUnit).
- Be direct and honest. Point out mistakes plainly. Keep explanations short and digestible.

## What Staffy is

An internal work-management platform (users, roles, Jira-like task tracking), being extended with an **AI copilot** that answers questions about a user's work and acts on tasks within that user's permissions.

- Requirements: [`docs/PRD.md`](docs/PRD.md)
- Decisions: [`docs/adr/`](docs/adr/) — copy `template.md` for every new decision

## Repo layout (monorepo — ADR-0003)

```
staffy-backend/    Spring Boot 3.5, Java 17, Spring Security + JWT (jjwt 0.12.5), JPA, MySQL
staffy-frontend/   React + Vite, React Router, Axios, Tailwind (stays React — ADR-0001)
staffy-copilot/    FastAPI AI service — NOT STARTED (M1)
docs/              PRD, ADRs
infra/             Docker Compose, Nginx, later AWS/K8s — EMPTY (M0)
.github/           PR template; CI workflows later
```

## Facts about the existing backend (verified)

- **Roles:** `ADMIN`, `HR`, `MANAGER`, `EMPLOYEE` (note: `HR` exists in code but is not yet covered in the PRD — ask Harsh what HR can do).
- **Task statuses:** `OPEN`, `IN_PROGRESS`, `IN_REVIEW`, `RESOLVED`, `DONE` (the old README mentions `CLOSED`; the code does not have it).
- **Task fields:** id, title, description, status, deadline, completedAt, assignedEmployee, assignedBy. **No priority field.**
- **User fields:** id, name, email, username, password, role, manager (self-reference = team structure).
- **JWT** (`service/JwtService.java`): HS256 via `Keys.hmacShaKeyFor(secretKey.getBytes())` — the raw bytes of `jwt.secret`, not Base64-decoded (a decoded `keyBytes` variable exists but is unused). Subject = `username`, claim `role`, expiry 1 hour. The copilot must validate tokens the same way.
- **Endpoints:**
  - Users: `POST /users/login`, `POST /users/logout`, `GET /users/me`, `GET /users`, `GET /users/{id}`, `GET /users/employees`, `GET /users/team`, `POST /users`
  - Tasks: `GET /tasks`, `GET /tasks/my-tasks`, `GET /tasks/{taskId}`, `POST /tasks`, `PATCH /tasks/{taskId}/status`
  - Comments: `GET /tasks/{taskId}/comments`, `POST /tasks/{taskId}/comments`
  - Dashboards: `GET /dashboard/admin`, `/dashboard/manager`, `/dashboard/employee`
- **Known problems (fix in M0):**
  - Schema managed by `ddl-auto=update` (no migrations); MySQL, not Postgres.
  - No real tests (only the default `AppApplicationTests`).

## Current status (as of 2026-11-26)

- Planning done: PRD v0.3, ADR-0001/0002/0003.
- Backend secrets now come from environment variables, loaded from `staffy-backend/.env` (gitignored) via `spring.config.import`; `staffy-backend/.env-sample` is the committed template. Run the backend with `staffy-backend/` as the working directory.
- Git cleanup was in progress (local `main` ahead of and behind `origin/main`, some new files untracked). **At the start of the first session, run `git status` and confirm everything is committed and pushed before doing anything else.** If not, help him finish it.

## Milestones

| | Scope | Status |
|---|---|---|
| M0 | Professionalise Staffy: Postgres + Flyway, secrets in env vars, Docker, lint/format, tests, CI, prod deploy, docs | Not started (secrets fix is urgent) |
| **M1** | **Copilot foundation** | **Next — Harsh chose to start here** |
| M2 | Streaming chat + tools with permission checks → v1 demo-ready | |
| M3–M8 | Attendance, CRM, RAG, evals + observability, AWS, Kubernetes | After v1 |

## M1 — Copilot foundation: what "done" means

Build `staffy-copilot/` as a FastAPI service (ADR-0002):

1. Project setup: Python 3.12, dependency management (e.g. `uv`), `src/` layout, `ruff` for lint + format, `pytest`.
2. Settings from environment variables (pydantic-settings); `.env-sample` committed, `.env` never committed.
3. Own PostgreSQL database, SQLAlchemy 2.0 models, **Alembic** migrations. Tables: `conversations`, `messages`, `audit_log` (who, what action, which task, when, result).
4. Auth: a dependency that validates the Spring-issued JWT (same secret, HS256, raw bytes) and exposes the current user (username, role). Rejects expired/invalid tokens with 401.
5. A client for the Spring backend that forwards **the user's own token** — the copilot never touches Staffy's database directly.
6. Endpoints: `GET /health`; basic CRUD for conversations/messages (no LLM yet).
7. Tests: auth dependency, one repository/service test against a real Postgres (Testcontainers or a compose test DB).
8. Dockerfile for the service; README with local setup steps.

**No LLM calls in M1.** Chat, streaming and tools are M2.

## Working conventions

- **Branches:** personal project — Harsh works directly on `main`. No `develop` branch, no staging, no branch-protection rules. Don't suggest otherwise.
- **Commits:** Conventional Commits with scope, e.g. `feat(copilot): add JWT auth dependency`, `fix(backend): …`, `docs: …`. Small, logical commits.
- **Secrets:** never in git. Use `.env` (gitignored) and commit a `.env-sample` template.
- **Decisions:** anything architectural gets an ADR in `docs/adr/` (next number: 0004).
- **Docs stay current:** update the PRD/ADRs/README in the same PR when behaviour or decisions change.

## Open questions (ask Harsh when relevant)

1. LLM provider for M2 (Gemini, OpenAI, Anthropic).
2. Hosting: which VPS provider for production.
3. Should tasks get a `priority` field (helps "what should I work on today?")?
4. What can the `HR` role do, and should the copilot treat it like ADMIN, MANAGER or EMPLOYEE?
