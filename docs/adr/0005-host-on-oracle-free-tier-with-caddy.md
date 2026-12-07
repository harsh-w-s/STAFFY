# ADR-0005: Host the demo on Oracle Cloud Always Free, with Caddy for HTTPS

- **Status:** Superseded by [ADR-0006](0006-host-demo-on-hugging-face-spaces.md) (no credit card available). The Oracle setup still works and is kept as option B in `infra/DEPLOY.md`.
- **Date:** 2026-12-07

## Context
The public demo must cost $0. The stack is 5 containers (2 databases, Spring, the copilot, Nginx) and needs about 3 GB of RAM. It needs HTTPS, and protection so visitors can't use up the free LLM quota.

## Options considered
1. **Oracle Cloud Always Free (ARM VM, up to 4 OCPU / 24 GB).** Runs the existing Docker Compose unchanged, never sleeps, free forever. Needs a card for identity checks, and idle servers can be reclaimed.
2. **Render / Koyeb free tiers.** No server to manage, but 512 MB per service, apps sleep when idle, and free databases expire. Too small for Spring + 2 databases.
3. **Google Cloud free e2-micro.** 1 GB RAM: too small.
4. **Paid VPS (~$5/month).** Simplest, but there's no budget.

## Decision
Oracle Always Free VM running `docker-compose.yml` + `docker-compose.prod.yml`. Caddy terminates HTTPS with automatic Let's Encrypt certificates for a free DuckDNS hostname. Abuse protection is layered: Nginx per-IP limits (chat and login), the copilot's per-user hourly limit, and an app-wide daily cap on chat messages.

## Consequences
- The same Compose file runs locally and in production; production only adds Caddy and hides port 3000.
- One server is a single point of failure, which is fine for a demo.
- The rate limits and the daily cap live in memory: they reset when the copilot restarts, and only work with one copilot instance.
- Moving to a paid VPS or AWS later only means repeating the same steps elsewhere.
