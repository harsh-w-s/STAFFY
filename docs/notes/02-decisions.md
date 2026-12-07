# Decisions (and why)

Each entry gives **what I chose → why → what it costs**.

### 1. The copilot is a separate Python service, not part of Spring
- **Why:** Python has the best AI tools (LLM SDKs, and later vector search and evals). Keeping it separate also means an AI failure can't take down the main app.
- **Cost:** two services to run, plus the login has to work across both (solved by sharing the JWT).
- Formal record: [ADR-0002](../adr/0002-copilot-as-separate-fastapi-service.md)

### 2. The copilot calls Spring with the user's own token
- **Why:** Spring already knows the permission rules. If the copilot had a "super-user" account, every rule would have to be copied, and one mistake would leak data. This way the AI **cannot** do more than the user can.
- **Cost:** some questions need several API calls instead of one database query.

### 3. "Confirm before write" is enforced in code, not in the prompt
- **Why:** a prompt like "always ask first" can be ignored or tricked. Here the write tools *physically can't* write: they only create a pending action, and only the Confirm endpoint runs it.
- **Cost:** one extra click for the user.

### 4. Gemini free tier, through an "OpenAI-compatible" API
- **Why:** the budget is $0. Gemini's free tier needs no card. Talking the OpenAI format means switching to Groq, OpenAI or Anthropic later only changes three settings, not code.
- **Cost:** rate limits, a smaller "lite" model, and on the free tier Google may use prompts to improve its products (fine for demo data).
- **Fallback:** the same API key works for all Gemini models. If the main model is busy (503) or over quota (429), the copilot tries a second free model (`gemini-3.1-flash-lite`).
- Formal record: [ADR-0004](../adr/0004-llm-via-openai-compatible-api-gemini-free-tier.md)

### 5. The copilot has its own database (Postgres)
- **Why:** chats and audit logs are the copilot's data. Sharing Spring's database would tie the two services together.
- **Cost:** two databases to run and back up.

### 6. Streaming with SSE, not WebSockets
- **Why:** the reply only flows one way (server to browser), and SSE is plain HTTP: simpler, and it works through proxies.
- **Detail:** the browser uses `fetch` + a stream reader, not `EventSource`, because `EventSource` can't send an `Authorization` header.

### 7. Each role only sees the tools it can use
- **Why:** an employee never gets `create_task`, which saves tokens and avoids confusing the model. Spring still checks everything anyway; this is a convenience, **not** the security.

### 8. Limits to control cost
- 30 messages per user per hour
- at most 5 model calls per message
- only the last 30 messages are sent to the model

### 9. Alembic migrations (not "auto-create tables")
- **Why:** every schema change is a versioned file, so every environment ends up with the same tables. This is the Python equivalent of Flyway. (The old Spring app still uses `ddl-auto=update`, which is on the list to fix later.)

### 10. Tooling: uv, ruff, pytest, async SQLAlchemy
- **uv:** fast installs, a lockfile, and it installs Python itself.
- **ruff:** lint and format in one tool.
- **async:** the copilot mostly *waits* (on Gemini, on Spring), and async lets one process serve many users while it waits.

### 12. Docker: one public address, with Nginx in front
- **What:** Nginx serves the React app and forwards `/api/…` to Spring and `/copilot/…` to the copilot. The databases aren't reachable from outside.
- **Why:** to the browser everything is one website, so there's no CORS setup to get wrong, and only one port needs to be open on the server.
- **Detail:** streaming needs `proxy_buffering off`. Otherwise Nginx collects the whole reply and sends it at once, and the "typing" effect disappears.

### 13. Multi-stage Docker builds
- **What:** one stage builds the app (Maven or Node, which are big), and a second, small stage only runs it (JRE or Nginx).
- **Why:** smaller images, quicker deploys, and no build tools in production. Apps run as a non-root user.

### 14. Secrets per environment
- `infra/.env` holds the real values and is gitignored. `.env-sample` documents every variable.
- Docker got a **newly generated** JWT secret. Old secrets are never reused, because one sits in git history.

### 15. Demo mode: seed data, one-click logins, nightly reset
- **What:** with `DEMO_ENABLED=true`, Spring seeds a small company (1 admin, 2 managers, 5 employees, 25 tasks, all dates relative to today) into an **empty** database. The login page shows "Try as Employee / Manager / Admin", and everything is wiped and re-seeded every night (`DEMO_RESET_CRON`).
- **Why:** a recruiter should try the copilot in one click, without signing up, and visitors' changes shouldn't pile up.
- **Safety:** the one-click login endpoint only exists in demo mode and can only log in as the 3 fixed demo accounts. Demo mode is off by default.
- **Cost:** a visitor's changes vanish at the next reset; that's intended.

### 16. Hosting: Hugging Face Spaces, everything in one container ($0, no card)
- **What:** Hugging Face runs one Docker container for free. My image runs all five pieces inside it (MySQL, Postgres, Spring, copilot, Nginx), kept alive by **supervisord**, a small process manager. HTTPS and the address come free.
- **Why:** the plan was a free Oracle server, but it needs a credit card. Other free hosts give 512 MB, and the stack needs ~3 GB.
- **Cost:** data resets on restart (demo mode re-seeds it), and the Space sleeps after 48 h without visitors (1–2 min to wake). Docker Compose is still how it runs locally.
- **Backup plan:** the Oracle + Caddy setup is built and documented as option B. Records: [ADR-0006](../adr/0006-host-demo-on-hugging-face-spaces.md), [ADR-0005](../adr/0005-host-on-oracle-free-tier-with-caddy.md)

### 17. Three layers of limits for a public demo
- **Per IP (Nginx):** 6 chat messages a minute, 10 logins a minute.
- **Per account (copilot):** 100 messages an hour. Demo visitors share accounts, so this alone isn't enough.
- **For everyone (copilot):** 500 chat messages a day, which keeps us inside Gemini's free quota.
- **Why layers:** each one closes a gap the others leave open: one person spamming, a shared account, and lots of visitors at once.

### 11. Monorepo, keep React (not Next.js)
- **Why:** it's built by one person and the services change together. Next.js would cost days and add nothing to an internal, login-only app.
- [ADR-0001](../adr/0001-keep-react-vite-for-v1.md), [ADR-0003](../adr/0003-monorepo.md)
