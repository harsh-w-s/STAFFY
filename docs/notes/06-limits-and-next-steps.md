# Limits and what I'd do next

Interviewers like it when you know your system's weak spots.

| Limit today | What I'd do next |
|---|---|
| The rate limits and the daily cap live in memory and reset on restart; they only work with one copilot instance | Move them to Redis |
| Per-IP limits treat everyone behind one office or campus network as one visitor | Per-visitor tokens, or higher limits |
| The demo runs everything in one container with no persistent disk: data resets on restart | Separate services and managed databases (e.g. option B, or AWS later) |
| The Space sleeps after 48 h without visitors; the next visitor waits 1–2 minutes | A paid always-on tier, or option B |
| No **evals**: answer quality is checked by hand | A fixed set of questions with expected answers, run on every change (planned M6) |
| Small "lite" model on a free tier | A stronger paid model behind the same settings |
| Spring uses `ddl-auto=update` and MySQL, with almost no tests | Flyway migrations, Postgres, tests for permissions (planned M0) |
| The JWT is stored in `localStorage` | HttpOnly cookies |
| No refresh token; a session lasts 1 hour | Refresh tokens |
| The copilot pulls up to 200 tasks and counts them itself | A dedicated Spring endpoint for workload |
| Tasks have no **priority** field, so "what should I work on?" uses deadlines only | Add priority |
| No observability (traces, token cost dashboards) | OpenTelemetry + logging per request |
| When the model proposes a change, the loop stops, so any explanation it would have written afterwards is lost (e.g. "what should I work on, then move it" only shows the card) | Let the model finish its text, then show the card |
| The older frontend code has 19 lint errors (e.g. functions used before they're declared in `useEffect`) | Clean up page by page and turn lint on in CI |
| All demo visitors share the same 3 demo accounts, so they can see each other's changes until the nightly reset | A separate sandbox per visitor |
| Copilot chats survive the demo reset but point to tasks that no longer exist | Clear the copilot's data in the same reset |
| Errors like "manager is not a manager" return 500 instead of 400 (old code) | Map `IllegalArgumentException` to 400 |
