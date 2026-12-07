---
title: Staffy
emoji: 🗂️
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
short_description: Work management with an AI copilot that acts on your tasks
---

# Staffy

A Jira-like work-management app (users, roles, tasks) with an **AI copilot**. The copilot answers questions about your work and changes tasks for you, but only within your permissions, and only after you click Confirm.

**Try it:** open the app and click **Try as Employee / Manager / Admin**. The demo data resets every night.

Source code and docs: [github.com/harsh-w-s/STAFFY](https://github.com/harsh-w-s/STAFFY)

This Space builds `infra/hf/Dockerfile` from the GitHub repo: one container running MySQL, Postgres, Spring Boot, the FastAPI copilot and Nginx.
