# Staffy — Product Requirements Document (PRD)

| | |
|---|---|
| **Status** | Draft v0.3 |
| **Owner** | Harshwardhan Solanki |
| **Last updated** | 2026-11-26 |
| **Scope of this version** | v1 = Milestones M0, M1, M2 |

---

## 1. Overview

Staffy is an internal work-management platform for small and mid-sized teams: users, roles and task tracking with a Jira-like workflow. This PRD covers turning Staffy into a production-grade product and adding an **AI copilot**: an assistant that understands a user's tasks and can act on them, within that user's permissions.

## 2. Problem

- **Employees** lose time working out what to focus on and clicking through the UI to update tasks.
- **Managers** have no quick way to see who is overloaded, what is stuck, or what happened on a task without reading through it manually.
- **The codebase** is not production-ready: no containers, no CI, no automated tests, no deployment, and MySQL locally only.

## 3. Goals (v1)

1. Make Staffy production-grade: containerised, tested, linted, with CI/CD and a live production deployment.
2. Add a Python AI copilot service that answers questions about the user's own work using real Staffy data.
3. Let the copilot take actions (for example, change a task's status) only with explicit user confirmation and only within the user's role.
4. Document the system well enough that a new developer could run it locally in under 15 minutes.

## 4. Non-goals (v1)

- Customer-facing portal or customer login
- Attendance and CRM modules (planned for M3 and M4)
- RAG / document search (M5)
- Migration of the frontend to Next.js (see [ADR-0001](adr/0001-keep-react-vite-for-v1.md))
- Payroll, email or calendar integrations, mobile app
- Multiple organisations (multi-tenancy)
- AWS and Kubernetes (M7, M8)

## 5. Users and roles

All users are internal to one organisation.

| Role | What they do in Staffy |
|---|---|
| **ADMIN** | Manages all users and tasks, sees organisation-wide activity |
| **MANAGER** | Creates and assigns tasks, tracks the team's progress |
| **EMPLOYEE** | Views assigned tasks and updates their status |

The copilot has **no role of its own**. It always acts as the logged-in user and inherits exactly that user's permissions.

## 6. User stories (v1)

### Employee
- As an employee, I can ask the copilot *"What should I work on today?"* and get an answer based on my real tasks, their priority and their due dates.
- As an employee, I can say *"Move task 42 to In Review"*, see a confirmation prompt, and have the status change only after I confirm.
- As an employee, I can ask about a task (*"What's the status of the payment bug?"*) and get its details.
- As an employee, I cannot use the copilot to view or change tasks I am not allowed to access.

### Manager
- As a manager, I can ask *"Who's overloaded this week?"* and get a correct breakdown of open tasks per team member.
- As a manager, I can ask the copilot to create and assign a task, with confirmation before it is saved.
- As a manager, I can ask *"What's stuck?"* and see tasks that haven't changed status for a set number of days.

### Admin
- As an admin, I can see a log of every action the copilot took, who it acted for, and when.

### Any user
- As a user, I see the copilot's reply stream in word by word rather than waiting for the full answer.
- As a user, my past conversations are saved and I can continue them.

## 7. Functional requirements

### M0 — Professionalise Staffy
- Move the database from MySQL to PostgreSQL, with schema managed by Flyway migrations.
- Dockerfiles for backend and frontend; a single `docker compose up` runs the whole stack locally.
- Linting and formatting enforced for Java and the frontend, with pre-commit hooks.
- Unit and integration tests for core backend logic (auth, task workflow, permissions).
- GitHub Actions CI on every pull request: lint, test, build.
- Automatic deployment: every push to `main` that passes CI deploys to production.
- Documentation: README, local setup guide, architecture overview, ADRs.

### M1 — Copilot foundation
- A separate **FastAPI** service (`staffy-copilot`) with its own PostgreSQL database.
- Database access with SQLAlchemy 2.0; schema changes via Alembic migrations.
- Validates the same JWT issued by the Spring backend; no separate login.
- Stores conversations, messages and an audit log of copilot actions.
- Health-check endpoint; included in Docker Compose, CI and both deployments.

### M2 — Chat and tools
- Chat endpoint with **streaming** responses (Server-Sent Events).
- Chat panel in the React frontend.
- Agent loop with tool calling. Initial tools:

| Tool | Action | Who can use it | Needs confirmation |
|---|---|---|---|
| `get_my_tasks` | List the user's tasks | All | No |
| `get_task` | Get one task's details | Anyone with access to it | No |
| `update_task_status` | Change a task's status | Assignee, manager, admin | **Yes** |
| `create_task` | Create and assign a task | Manager, admin | **Yes** |
| `team_workload` | Open tasks per team member | Manager, admin | No |
| `stale_tasks` | Tasks unchanged for N days | Manager, admin | No |

- Every tool calls the Spring backend **with the user's own token**, so the backend enforces permissions. The copilot never bypasses it.
- Every write action is recorded in the audit log.

## 8. Non-functional requirements

- **Security:** no secrets in git; the copilot cannot exceed the user's permissions; user input is never executed as instructions to tools without validation.
- **Reliability:** if the LLM provider fails, the user sees a clear error and the rest of Staffy keeps working.
- **Performance:** first streamed token in under 3 seconds for typical questions.
- **Cost:** token usage per conversation is logged.
- **Maintainability:** every change goes through a pull request with passing CI.

## 9. Definition of done (v1)

v1 is done when **all** of these are true:

- [ ] An employee asks *"What should I work on today?"* and gets an answer based on their real tasks.
- [ ] The copilot changes a task's status only after the user confirms.
- [ ] A manager asks *"Who's overloaded?"* and gets a correct answer.
- [ ] An employee cannot use the copilot to read or change a task outside their access.
- [ ] Both services run with one `docker compose up`.
- [ ] CI runs lint and tests on every push to `main`; production deploys automatically.
- [ ] README lets a new developer run the project locally.

## 10. Milestones

| Milestone | Scope | Target |
|---|---|---|
| **M0** | Professionalise Staffy | Week 1 |
| **M1** | Copilot foundation | Week 2 |
| **M2** | Chat + tools → **v1 demo-ready** | Week 3 |
| M3 | Attendance | After v1 |
| M4 | CRM | After v1 |
| M5 | RAG (past tasks, company handbook) | After v1 |
| M6 | Evals + observability | After v1 |
| M7 | AWS | After v1 |
| M8 | Kubernetes (learning stage) | After v1 |

### Planned scope for later modules (not v1)

**Attendance (M3):** daily check-in and check-out, own attendance history, manager view of the team for today and this week. Leave requests and approvals in a later version. New copilot tool: *"Who's absent today?"*

**CRM (M4):** companies, contacts, and deals moving through a pipeline (Lead → Qualified → Proposal → Won/Lost), with an owner per deal, notes and an activity log. New copilot tool: *"Which of my deals have gone quiet for two weeks?"*

## 11. Development process

- **Branches:** personal project — work happens directly on `main`. A short-lived branch is optional for large or risky changes.
- **CI** runs lint and tests on every push to `main`; a green build deploys to production.
- **Releases:** milestones are tagged with a version (`v0.1.0`) and a changelog entry.
- **Commits:** Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:` …).
- **Planning:** GitHub Issues grouped into milestones on a GitHub Projects board.

## 12. Decisions

| ID | Decision | Status |
|---|---|---|
| [ADR-0001](adr/0001-keep-react-vite-for-v1.md) | Keep React + Vite for v1; revisit Next.js after v1 | Accepted |
| [ADR-0002](adr/0002-copilot-as-separate-fastapi-service.md) | Copilot is a separate Python (FastAPI) service with its own database | Accepted |
| [ADR-0003](adr/0003-monorepo.md) | One monorepo for all services | Accepted |
| [ADR-0004](adr/0004-llm-via-openai-compatible-api-gemini-free-tier.md) | LLM through an OpenAI-compatible API; Gemini free tier by default | Accepted |

## 13. Open questions

1. ~~Which LLM provider for v1?~~ Decided: Gemini free tier via an OpenAI-compatible API ([ADR-0004](adr/0004-llm-via-openai-compatible-api-gemini-free-tier.md)).
2. Hosting for production: which VPS provider?
3. Do tasks need priority and due-date fields for *"What should I work on today?"* to work well? (Check the current schema.)
