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
  - `application.properties` is tracked in git and contained the DB password and JWT secret → must use env vars; the JWT secret must be rotated.
  - Schema managed by `ddl-auto=update` (no migrations); MySQL, not Postgres.
  - No real tests (only the default `AppApplicationTests`).
  - `service/Test.java` is leftover scratch code.

## Current status (as of 2026-11-26)

- Planning done: PRD v0.2, ADR-0001/0002/0003.
- Harsh was cleaning up git: an unfinished merge on `main` plus ~1,700 lines of uncommitted changes. **At the start of the first session, run `git status` and confirm the tree is clean and the merge is finished before doing anything else.** If not, help him finish it.
- `develop` branch may not exist yet — check.

## Milestones

| | Scope | Status |
|---|---|---|
| M0 | Professionalise Staffy: Postgres + Flyway, secrets in env vars, Docker, lint/format, tests, CI, staging + prod deploy, docs | Not started (secrets fix is urgent) |
| **M1** | **Copilot foundation** | **Next — Harsh chose to start here** |
| M2 | Streaming chat + tools with permission checks → v1 demo-ready | |
| M3–M8 | Attendance, CRM, RAG, evals + observability, AWS, Kubernetes | After v1 |

## M1 — Copilot foundation: what "done" means

Build `staffy-copilot/` as a FastAPI service (ADR-0002):

1. Project setup: Python 3.12, dependency management (e.g. `uv`), `src/` layout, `ruff` for lint + format, `pytest`.
2. Settings from environment variables (pydantic-settings); `.env.example` committed, `.env` never committed.
3. Own PostgreSQL database, SQLAlchemy 2.0 models, **Alembic** migrations. Tables: `conversations`, `messages`, `audit_log` (who, what action, which task, when, result).
4. Auth: a dependency that validates the Spring-issued JWT (same secret, HS256, raw bytes) and exposes the current user (username, role). Rejects expired/invalid tokens with 401.
5. A client for the Spring backend that forwards **the user's own token** — the copilot never touches Staffy's database directly.
6. Endpoints: `GET /health`; basic CRUD for conversations/messages (no LLM yet).
7. Tests: auth dependency, one repository/service test against a real Postgres (Testcontainers or a compose test DB).
8. Dockerfile for the service; README with local setup steps.

**No LLM calls in M1.** Chat, streaming and tools are M2.

## Working conventions

- **Branches:** `main` (prod), `develop` (staging), short-lived `feat/*`, `fix/*`, `chore/*`, `docs/*` off `develop`. No direct pushes to `main` or `develop` — always a PR.
- **Commits:** Conventional Commits with scope, e.g. `feat(copilot): add JWT auth dependency`, `fix(backend): …`, `docs: …`. Small, logical commits.
- **PRs:** one issue/feature per PR; fill in the PR template; CI must pass once CI exists.
- **Secrets:** never in git. Use `.env` (gitignored) and commit `.env.example`.
- **Decisions:** anything architectural gets an ADR in `docs/adr/` (next number: 0004).
- **Docs stay current:** update the PRD/ADRs/README in the same PR when behaviour or decisions change.

## Open questions (ask Harsh when relevant)

1. LLM provider for M2 (Gemini, OpenAI, Anthropic).
2. Hosting: one VPS for staging + prod, or separate.
3. Should tasks get a `priority` field (helps "what should I work on today?")?
4. What can the `HR` role do, and should the copilot treat it like ADMIN, MANAGER or EMPLOYEE?
