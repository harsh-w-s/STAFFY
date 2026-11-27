# Staffy engineering notes

Short notes on how Staffy works, why it's built this way, and what went wrong along the way. Each note is meant to be read in a few minutes.

| File | Read it to answer… |
|---|---|
| [01-how-it-works.md](01-how-it-works.md) | "Walk me through the architecture." |
| [02-decisions.md](02-decisions.md) | "Why did you choose X?" |
| [03-bugs-and-challenges.md](03-bugs-and-challenges.md) | "Tell me about a hard bug" or "a challenge you faced." |
| [04-security.md](04-security.md) | "How do you stop the AI from doing something it shouldn't?" |
| [05-concepts.md](05-concepts.md) | The terms you need to explain clearly (JWT, SSE, tool calling…) |
| [06-limits-and-next-steps.md](06-limits-and-next-steps.md) | "What would you improve?" "What are the weaknesses?" |
| [07-interview-questions.md](07-interview-questions.md) | Likely questions, with short answers |

## The 30-second pitch

> Staffy is a work-management app (users, roles, Jira-style tasks) built with Spring Boot and React. I added an **AI copilot**: a separate Python/FastAPI service where you can ask "What should I work on today?" or "Who's overloaded?" and get answers from your real data. It can also change tasks, but **only after you click Confirm**, and it can never do more than your own account is allowed to do, because every call goes through the Spring backend **using your own login token**.

These notes are updated whenever something worth explaining happens.
