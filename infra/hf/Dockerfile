# All-in-one image for Hugging Face Spaces (free, one container).
# Runs MySQL, Postgres, Spring, the copilot and Nginx together under supervisord.
# Data lives inside the container and is lost on restart: demo mode re-seeds it.
#
# On Hugging Face, this file sits in the Space repo next to README.md and pulls
# the code from GitHub (SOURCE=github, the default).
# Locally, from the repo root:
#   docker build -f infra/hf/Dockerfile --build-arg SOURCE=local -t staffy-hf .

ARG SOURCE=github

# ---- Source code: from the local checkout, or cloned from GitHub ----
FROM scratch AS src-local
COPY . /src

FROM alpine/git AS src-github
ARG REPO=harsh-w-s/STAFFY
ARG REF=main
# Changes whenever the branch moves, so Docker re-clones instead of using its cache.
ADD https://api.github.com/repos/${REPO}/commits/${REF} /tmp/version.json
RUN git clone --depth 1 --branch ${REF} https://github.com/${REPO}.git /src

FROM src-${SOURCE} AS src

# ---- Build the backend (Spring) ----
FROM maven:3.9-eclipse-temurin-17 AS backend
WORKDIR /app
COPY --from=src /src/staffy-backend/pom.xml .
RUN mvn -q -B dependency:go-offline
COPY --from=src /src/staffy-backend/src ./src
RUN mvn -q -B -DskipTests package && cp target/app-*.jar /app.jar

# ---- Build the frontend (React) ----
FROM node:22-alpine AS frontend
WORKDIR /app
COPY --from=src /src/staffy-frontend/package.json /src/staffy-frontend/package-lock.json ./
RUN npm ci
COPY --from=src /src/staffy-frontend/ ./
RUN VITE_API_URL=/api VITE_COPILOT_URL=/copilot npm run build

# ---- Runtime: everything in one Ubuntu container ----
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
# Don't let the Postgres package create its own cluster; start.sh makes one.
RUN mkdir -p /etc/postgresql-common/createcluster.d \
 && echo "create_main_cluster = false" > /etc/postgresql-common/createcluster.d/no-main.conf \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
      openjdk-17-jre-headless mysql-server-core-8.0 postgresql-16 \
      nginx supervisor python3.12 ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON=/usr/bin/python3.12 \
    UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1

# Copilot (Python)
WORKDIR /opt/staffy/copilot
COPY --from=src /src/staffy-copilot/pyproject.toml /src/staffy-copilot/uv.lock /src/staffy-copilot/README.md ./
RUN uv sync --locked --no-dev --no-install-project
COPY --from=src /src/staffy-copilot/alembic.ini ./
COPY --from=src /src/staffy-copilot/alembic ./alembic
COPY --from=src /src/staffy-copilot/src ./src
RUN uv sync --locked --no-dev

# Backend and frontend builds
COPY --from=backend /app.jar /opt/staffy/backend/app.jar
COPY --from=frontend /app/dist /usr/share/nginx/html

# Process config. The site config is the same nginx.conf as Docker Compose, adapted:
# port 7860, services on localhost, and the visitor IP taken from Hugging Face's proxy.
COPY --from=src /src/infra/hf/start.sh /src/infra/hf/supervisord.conf /src/infra/hf/nginx-main.conf /etc/staffy/
COPY --from=src /src/staffy-frontend/nginx.conf /etc/staffy/site.conf
RUN sed -i \
      -e 's/listen 80;/listen 7860;/' \
      -e 's#http://backend:8080#http://127.0.0.1:8080#g' \
      -e 's#http://copilot:8000#http://127.0.0.1:8000#g' \
      -e '/set_real_ip_from/d' \
      -e 's/real_ip_recursive on;/real_ip_recursive off;\n    set_real_ip_from 0.0.0.0\/0;/' \
      /etc/staffy/site.conf \
 && grep -q 'listen 7860;' /etc/staffy/site.conf \
 && ! grep -qE 'backend:8080|copilot:8000' /etc/staffy/site.conf \
 && grep -q 'set_real_ip_from 0.0.0.0/0;' /etc/staffy/site.conf \
 && chmod +x /etc/staffy/start.sh

# Hugging Face runs the container as user 1000 ("ubuntu" in this image).
USER 1000
ENV HOME=/home/ubuntu
EXPOSE 7860
CMD ["/etc/staffy/start.sh"]
