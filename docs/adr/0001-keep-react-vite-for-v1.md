# ADR-0001: Keep React + Vite for v1

- **Status:** Accepted
- **Date:** 2026-11-21

## Context
Staffy's frontend is a React single-page app built with Vite. Migrating to Next.js was considered, partly to reuse Next.js experience. Staffy is an internal tool where every page sits behind a login, so Next.js's main strengths (SEO and fast first page load through server rendering) bring little benefit. The priority is a demo-ready v1 within about three weeks.

## Options considered
1. **Keep React + Vite** — no migration cost; time goes into the copilot. Cons: no built-in server layer for proxying or secure cookies.
2. **Migrate to Next.js** — gains server routes (a backend-for-frontend layer) and practice with Next.js. Cons: days of migration work with no user-facing benefit for v1.
3. **Separate Next.js app for the copilot** — rejected: two frontends mean two login flows, two design systems and double maintenance.

## Decision
Keep React + Vite for v1. The copilot chat lives inside the existing frontend.

## Consequences
- All v1 frontend effort goes to the copilot chat panel.
- The frontend calls the copilot service directly, so CORS and token handling must be configured in the copilot.
- Revisit after v1; if Next.js is adopted, a new ADR supersedes this one.
