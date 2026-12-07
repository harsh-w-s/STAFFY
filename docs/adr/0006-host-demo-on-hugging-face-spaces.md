# ADR-0006: Host the public demo on Hugging Face Spaces (one container)

- **Status:** Accepted
- **Date:** 2026-12-07

## Context
ADR-0005 chose an Oracle Always Free VM, but Oracle needs a credit card for identity checks and none is available. The demo must still cost $0 and need no card.

## Options considered
1. **Hugging Face Spaces (Docker, free CPU tier).** No card. 2 vCPU / 16 GB RAM, free HTTPS address. But only **one container**, no persistent disk on the free tier, and it sleeps after 48 h without visitors.
2. **Render / Koyeb free tiers.** 512 MB per service and sleep after ~15 min: too small for Spring + 2 databases.
3. **Azure for Students.** Only for current students.

## Decision
Hugging Face Spaces, with an all-in-one image (`infra/hf/Dockerfile`): MySQL, Postgres, Spring, the copilot and Nginx run under supervisord. The Space holds only the Dockerfile and a README; the image clones the GitHub repo at build time. Nginx reuses `staffy-frontend/nginx.conf`, adapted with `sed` at build time.

## Consequences
- Docker Compose stays the way to run locally (and on a VM, option B in `infra/DEPLOY.md`).
- Data is lost on every restart. That's fine because demo mode re-seeds an empty database.
- Cold start after sleeping: 1–2 minutes for the first visitor.
- Per-IP limits rely on the IP that Hugging Face's proxy puts in `X-Forwarded-For`.
