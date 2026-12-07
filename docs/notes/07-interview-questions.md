# Likely questions, short answers

**"Walk me through the architecture."**
React frontend, a Spring Boot backend for users and tasks, and a separate FastAPI copilot service with its own Postgres. The copilot calls Gemini for the language part and Spring for the data, always with the user's own token. → [01](01-how-it-works.md)

**"How does the AI get real data?"**
Tool calling. I describe functions like `get_my_tasks` to the model. When it asks for one, my code calls Spring and gives the result back. The model never touches the database.

**"How do you stop the AI from doing something harmful?"**
Three layers:
1. It acts with the user's own permissions, so Spring enforces them.
2. Writes are only proposals until the user clicks Confirm, and that's enforced in code, not in the prompt.
3. Every attempted change is audit-logged.

**"What about prompt injection?"**
I assume it will happen. Even a hijacked model can only *propose* a change the user then sees, and it can only touch what the user could touch anyway.

**"Hardest bug?"**
Gemini streamed two parallel tool calls with the same index, and my parser merged them into one fake tool. I fixed it by splitting on the call id and added a test with Gemini's real format. → [03](03-bugs-and-challenges.md) #1

**"Why FastAPI / Python and not add it to Spring?"**
Python has the better AI ecosystem, and as a separate service an AI outage can't take down the core app. → [02](02-decisions.md)

**"Why Gemini?"**
Zero budget. It has a free tier with good tool calling. I used the OpenAI-compatible API, so changing provider is a config change.

**"How do you control cost?"**
- free tier, so the hard cap is $0
- 30 messages per user per hour
- at most 5 model calls per message
- only recent history is sent
- token usage is stored per message

**"How did you test it?"**
pytest with a real Postgres, Spring mocked with `respx`, and a **fake LLM** that plays back scripted replies. That lets me test the agent loop exactly, including "a write never happens before Confirm". I also tested end to end in the browser with real Gemini.

**"Why SSE and not WebSockets?"**
The data only flows one way, and SSE is plain HTTP: simpler, and proxy friendly.

**"How is it hosted, and what did it cost?"**
$0, and no card: Hugging Face Spaces runs one Docker container, so my image runs all five pieces inside it under supervisord. Locally it's Docker Compose, and I also built an Oracle VM + Caddy setup as a backup plan. The LLM is Gemini's free tier, protected by three layers of limits.

**"How can someone try it?"**
Demo mode seeds a sample company and adds one-click "Try as Employee / Manager / Admin" logins. The data resets every night.

**"What would you improve?"** → [06](06-limits-and-next-steps.md)
Evals, a Redis rate limit, a stronger model, and Flyway plus tests for the Spring side.
