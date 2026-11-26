# ADR-0002: Copilot as a separate FastAPI service

- **Status:** Accepted
- **Date:** 2026-11-21

## Context
Staffy's backend is Spring Boot. The AI copilot needs the Python AI ecosystem (LLM SDKs, embeddings, vector search, eval tooling), which is far richer than Java's.

## Options considered
1. **Build the copilot inside Spring Boot** — one service to run. Cons: weaker AI libraries; mixes AI experimentation into the core system.
2. **Separate Python (FastAPI) service** — best AI tooling; can be deployed and scaled independently; a failure in the AI path doesn't take down core Staffy. Cons: two services, cross-service authentication.

## Decision
Build `staffy-copilot` as a separate FastAPI service with its **own PostgreSQL database** (conversations, messages, audit log, later embeddings). It validates the JWT issued by Spring Boot and calls Spring's REST APIs **with the user's own token**, so all permission checks stay in Spring.

## Consequences
- The JWT signing secret (or public key) must be shared between the two services.
- The copilot never writes to Staffy's database directly; it only uses Spring's APIs.
- Docker Compose, CI and deployment must handle two backend services and two databases.
