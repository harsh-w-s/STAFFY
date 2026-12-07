# Bugs and challenges

Each entry gives **what happened → why → fix → lesson**. Good material for "tell me about a hard bug".

---

### 1. ⭐ The AI merged two tool calls into one fake tool
**What happened:** a manager asked *"Who's overloaded, and what's stuck?"* and got an error ("400").

**Why:** to answer both parts at once, Gemini asked for **two tools in the same reply**: `team_workload` and `stale_tasks`. The reply is **streamed in small pieces**, and each piece carries a number (an "index") saying which tool call it belongs to.
- OpenAI gives the two calls different numbers (0 and 1).
- Gemini gave **both the number 0**, with different ids.

My code grouped pieces by that number, so it glued them together: name `team_workloadstale_tasks`, arguments `{}{"days":7}`. That tool doesn't exist, so the next request to Gemini was rejected.

**Fix:** a call with a **new id** starts a new tool call, even when the number is the same. I added a test using Gemini's exact format.

**Lesson:** "compatible" APIs aren't identical. Test with the real provider, and save the provider's exact output as a test case.

---

### 2. Gemini needs a hidden field sent back
**What:** with tool calls, Gemini adds an extra field, `thought_signature`, a kind of "receipt" for its reasoning. If you don't send it back on the next request, the request fails.

**Fix:** the client keeps **any extra fields** on each tool call and sends them back unchanged.

**Lesson:** pass through what you don't understand instead of dropping it.

---

### 3. Spring signed tokens with HS512, not HS256
**What:** the copilot rejected every real login token, even though the secret was identical (I compared hashes of both values).

**Why:** the Java library (jjwt) **picks the algorithm from the secret's length**. An 80-character secret means HS512. The copilot only accepted HS256.

**Fix:** accept HS256, HS384 and HS512. It's still HMAC only, so it's safe. The tests now cover all three.

**Lesson:** test with a **real** token from the other system, not only one you made yourself. My own tests passed because I minted the tokens myself.

---

### 4. A useless line that could break every login
**What:** Spring's `JwtService` Base64-decoded the secret but never used the result. The decode still **ran**, so any secret that wasn't valid Base64 (e.g. one with `_` in it) crashed every login.

**Fix:** deleted the line. Behaviour is unchanged, but it can no longer crash.

---

### 5. Double-clicking Confirm could run an action twice
**What:** the first version locked the row, but saving the audit entry released the lock before the status changed. A fast second click could run the action again.

**Fix:** one atomic SQL statement *claims* the action: `UPDATE … SET status='executing' WHERE status='pending'`. Only one request can win; the second gets "409 already executing".

**Lesson:** for "do this once" operations, make the claim a single atomic step.

---

### 6. "What's stuck?" had no data to work with
**What:** tasks had no "last changed" time, so "stuck for 7 days" couldn't be computed.

**Fix:** added `updatedAt` to Spring's `Task`. Hibernate's `@UpdateTimestamp` fills it in automatically.

---

### 7. The free LLM tier fought back
- `gemini-2.5-flash` → "not available to new users".
- The bigger new models → "503 high demand" on the free tier.
- **Fix:** use `gemini-3.5-flash-lite` (fast, reliable tool calls), plus an automatic fallback model and clear "try again later" messages.

---

### 8. Docker broke because the C: drive was full
**What:** the first Docker build failed with "read-only file system", then "input/output error".

**Why:** Docker Desktop keeps everything in one big virtual-disk file, which was on C:, and C: had only 1 GB free. The disk filled up partway through downloading images, and Docker's storage became read-only and partly corrupted.

**Fix:** moved Docker's disk to D: (Docker Desktop → Settings → Resources → Disk image location), wiped its data, and rebuilt.

**Lesson:** a strange error "inside" a tool is often the machine itself. Check disk space early.

---

### 9. The manager dashboard always showed 0 tasks
**What:** a manager with a full team saw "0 tasks" on their dashboard. Team size was right; every task count was 0.

**Why:** Spring Data builds the SQL from the **method name**. `countByAssignedEmployeeManager_Id` was meant as "task → employee → manager → id", but Spring split the name differently and produced `WHERE employee.id = ?`. So it compared the *employee's* id with the *manager's* id, which never matched.

**Fix:** spell the path out with underscores: `countByAssignedEmployee_Manager_Id`. Found by reading the SQL Hibernate logged (`show-sql`).

**Also:** managers could assign tasks to *anyone*, while the dashboard counts only their *team*. Now Spring returns 403 if a manager assigns outside their team, so both views agree.

**Lesson:** "magic" method names are convenient but fragile. Check the generated SQL, and test queries with real data.

---

### 10. Docker Desktop wouldn't start
**What:** Docker Desktop crashed at startup with "The file cannot be accessed by the system".

**Why:** a leftover Unix socket file (`docker-secrets-engine\engine.sock`) from an earlier session. Windows couldn't open or delete it, so Docker couldn't create a new one.

**Fix:** renamed the folder that held it; Docker created a fresh one and started.

**Lesson:** read the tool's own log (`AppData\Local\Docker\log`) instead of guessing; the exact error was there.

---

### Smaller ones
- **Streaming and database sessions:** a streamed reply outlives the normal request, so the chat stream opens its **own** database session.
- **Test cleanup failed** after adding a new table with a foreign key; the new table had to be added to the `TRUNCATE` list.
- **Streaming behind Nginx:** by default Nginx buffers responses, so the whole reply would arrive at once. `proxy_buffering off` on `/copilot/` fixes it. I verified it by checking that the events arrived seconds apart.
- **Creating an admin or manager crashed:** `POST /users` always looked up a manager, even when none was given. Now only employees need a manager.
- **One container, five programs:** Nginx, MySQL and Postgres usually expect root and system folders. On Hugging Face everything runs as a normal user, so each one is pointed at `/tmp` for data, sockets and temp files.
- **Login blocked by CORS behind a proxy:** the browser's Origin is `https://…hf.space`, but Spring sees plain `http` behind the proxy, so it treats even same-site calls as cross-origin. The container reads `SPACE_HOST` (set by Hugging Face) and allows exactly that address.
- **Nginx "429" pages were HTML:** the app expects JSON errors. An `error_page 429` block returns `{"detail": …}`, so the chat shows a readable message.
- **Demo data looked fresh everywhere:** Hibernate sets `updatedAt` to "now" on insert, so no seeded task looked stuck. The seeder backdates it with one SQL update after saving.
