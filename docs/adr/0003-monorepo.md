# ADR-0003: One monorepo for all services

- **Status:** Accepted
- **Date:** 2026-11-21

## Context
Staffy has three parts: Spring Boot backend, React frontend, and the new FastAPI copilot. They are built by one developer and change together often (for example, a new copilot tool may need a new backend endpoint and frontend change).

## Options considered
1. **Monorepo** — one place for code, docs and CI; one PR can change several services together. Cons: CI must avoid running every service's pipeline on every change.
2. **One repository per service** — clear separation. Cons: cross-service changes need several PRs; docs and issues get scattered.

## Decision
Keep a single repository. Each service lives in its own top-level folder: `staffy-backend/`, `staffy-frontend/`, `staffy-copilot/`. Shared docs live in `docs/`, deployment files in `infra/`.

## Consequences
- CI uses path filters so a change in `staffy-frontend/` only runs frontend checks.
- Each service keeps its own README, dependencies and Dockerfile.
