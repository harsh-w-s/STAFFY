# Concepts to explain clearly

One short explanation each, with the Java/Spring equivalent where there is one.

**JWT:** a signed "ID card" the server gives you at login. It contains your username, role and expiry time. Anyone holding the secret can check the signature; nobody can change the contents without breaking it. HS256/384/512 are the same HMAC signing method at different strengths.

**Tool calling (function calling):** you describe functions to the LLM (name, purpose, parameters). Instead of answering, the model can reply "call `get_task` with `task_id=8`". **Your code** runs the function and sends back the result. The model never runs anything itself.

**Agent loop:** repeat *ask model → run the tools it asks for → give it the results* until it answers in plain text, with a step limit so it can't loop forever.

**System prompt:** hidden instructions sent first on every request: who the user is, today's date, the rules.

**Streaming / SSE (Server-Sent Events):** the server keeps the HTTP response open and sends `data: {...}` lines as they're ready. That's why the reply appears word by word. It's one-way, server to browser.

**OpenAI-compatible API:** many providers (Gemini, Groq…) accept the same request format as OpenAI, so one client works with all of them.

**Tokens (LLM):** pieces of text the model reads and writes, roughly ¾ of a word. Cost and limits are counted in tokens.

**Alembic migration:** a versioned script that changes the database schema. The Flyway equivalent.

**SQLAlchemy:** Python's ORM. The Hibernate/JPA equivalent.

**FastAPI `Depends()`:** dependency injection, like Spring `@Autowired`. Used here for "give me the current user" and "give me a DB session".

**Pydantic:** request and response models with validation. Like DTOs plus Bean Validation.

**async / await:** while one request waits on the network (Gemini, Spring), the same process serves others. Good for services that mostly wait.

**Atomic update:** a single SQL statement that checks and changes a row in one step, so two requests can't both win.

**Rate limiting (sliding window):** remember each user's message times and refuse once there are more than 30 in the last hour.

**Docker / Docker Compose:** a container packages an app with everything it needs. Compose starts several containers (app, databases) together with one command.
