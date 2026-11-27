# How it works

## The pieces

```
 Browser (React)
   │  login → gets a JWT from Spring
   │
   ├──► Spring Boot backend  (users, tasks, permissions)  ──► MySQL
   │
   └──► Copilot (FastAPI)     (chat, tools, audit log)     ──► Postgres
            │
            ├──► Gemini (LLM)
            └──► Spring Boot, using the USER'S OWN token
```

- **Spring Boot**: the original app. It owns users and tasks, and it decides who can do what.
- **Copilot**: a new Python service. It stores chats and an audit log in its **own** database. It never touches Spring's database.
- **Gemini**: the LLM. It only sees what the copilot sends it.

## One chat message, step by step

Example: an employee asks *"What should I work on today?"*

1. **The browser** sends the message to the copilot with the same JWT it got at login.
2. **The copilot checks the JWT** using the secret it shares with Spring. That gives it the username and role, so the copilot has no login of its own.
3. **The copilot calls Gemini** with:
   - a short system prompt: who the user is, their role, today's date and the rules
   - the recent chat history
   - the list of **tools** this role may use
4. **Gemini replies with a tool call**: "call `get_my_tasks`".
5. **The copilot runs the tool.** It calls Spring's `GET /tasks/my-tasks` **with the user's token**, so Spring returns only that user's tasks.
6. **The tool result goes back to Gemini**, which writes the answer: overdue first, then the nearest deadline.
7. **The answer streams back** to the browser word by word (SSE).

Steps 4 to 6 can repeat up to 5 times per message. That repetition is the **agent loop**.

## When the user wants to change something

*"Move task 8 to In Progress"*

1. Gemini calls `update_task_status`.
2. The copilot does **not** change anything. It checks that the task exists and that the user can see it, then saves a **pending action** and sends a **Confirm / Cancel card** to the browser. The loop stops there.
3. The user clicks **Confirm**, and the browser calls `POST /actions/{id}/confirm`.
4. Only now does the copilot call Spring's `PATCH /tasks/8/status`, again with the user's token. **Spring checks the permission again.**
5. The result goes into the **audit log**: who, what, which task, and whether it succeeded or was denied.

## The 6 tools

| Tool | What it does | Who gets it |
|---|---|---|
| `get_my_tasks` | My open tasks, with days left and overdue flags | everyone |
| `get_task` | One task, plus its comments | everyone |
| `update_task_status` | Change status **(needs Confirm)** | everyone (Spring still checks) |
| `team_workload` | Open and overdue counts per person | manager, admin |
| `stale_tasks` | Open tasks unchanged for N days | manager, admin |
| `create_task` | Create and assign a task **(needs Confirm)** | manager, admin |

## Copilot database tables

- `conversations`, `messages`: chat history. Messages also record token usage, which tracks cost.
- `pending_actions`: proposed changes waiting for Confirm.
- `audit_log`: every change the copilot attempted. Admins can read it.
