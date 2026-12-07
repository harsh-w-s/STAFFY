#!/bin/bash
# Entry point of the all-in-one image: prepares settings and databases, then hands
# over to supervisord, which runs MySQL, Postgres, Spring, the copilot and Nginx.
set -euo pipefail

VAR=/tmp/staffy
mkdir -p "$VAR"/{mysql,pg,run,nginx}
chmod 700 "$VAR"/mysql "$VAR"/pg

rand() { head -c 256 /dev/urandom | tr -dc 'A-Za-z0-9' | cut -c1-"$1"; }

# Internal passwords: the databases are only reachable inside this container, and
# their data is thrown away on restart, so new random values every start are fine.
MYSQL_PASSWORD="$(rand 32)"
MYSQL_ROOT_PASSWORD="$(rand 32)"
POSTGRES_PASSWORD="$(rand 32)"
# Set JWT_SECRET as a Space secret to keep people logged in across restarts.
export JWT_SECRET="${JWT_SECRET:-$(rand 86)}"
# Hugging Face sets SPACE_HOST (e.g. harsh-w-s-staffy.hf.space). Spring's CORS check needs
# the public address, because the browser's Origin is https://<that host>.
if [ -n "${SPACE_HOST:-}" ]; then
  PUBLIC_URL="${PUBLIC_URL:-https://${SPACE_HOST}}"
fi
PUBLIC_URL="${PUBLIC_URL:-http://localhost:7860}"

# Spring backend
export DB_URL="jdbc:mysql://127.0.0.1:3306/staffy?allowPublicKeyRetrieval=true&useSSL=false"
export DB_USERNAME=staffy DB_PASSWORD="$MYSQL_PASSWORD"
export CORS_ALLOWED_ORIGINS="$PUBLIC_URL"
export DEMO_ENABLED="${DEMO_ENABLED:-true}"
export DEMO_RESET_CRON="${DEMO_RESET_CRON:-0 0 3 * * *}"
# Public demo password (shown in the README); override with a Space variable if you like.
export DEMO_PASSWORD="${DEMO_PASSWORD:-Demo@1234}"

# Copilot
export DATABASE_URL="postgresql+asyncpg://staffy_copilot:${POSTGRES_PASSWORD}@127.0.0.1:5432/postgres"
export STAFFY_API_URL=http://127.0.0.1:8080
export CORS_ORIGINS="$PUBLIC_URL"
export CHAT_RATE_LIMIT_PER_HOUR="${CHAT_RATE_LIMIT_PER_HOUR:-100}"
export CHAT_DAILY_LIMIT="${CHAT_DAILY_LIMIT:-500}"
[ -n "${LLM_API_KEY:-}" ] || echo "WARNING: LLM_API_KEY is not set; the copilot can't answer."

# MySQL: create the data directory once, then (on every start) the database and user.
if [ ! -d "$VAR/mysql/mysql" ]; then
  echo "Initialising MySQL..."
  mysqld --no-defaults --initialize-insecure --datadir="$VAR/mysql" --log-error-verbosity=1
fi
cat > "$VAR/run/mysql-init.sql" <<SQL
ALTER USER 'root'@'localhost' IDENTIFIED BY '${MYSQL_ROOT_PASSWORD}';
CREATE DATABASE IF NOT EXISTS staffy;
CREATE USER IF NOT EXISTS 'staffy'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}';
ALTER USER 'staffy'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}';
GRANT ALL ON staffy.* TO 'staffy'@'%';
SQL
chmod 600 "$VAR/run/mysql-init.sql"

# Postgres: one cluster whose superuser is the copilot's user.
if [ ! -f "$VAR/pg/PG_VERSION" ]; then
  echo "Initialising Postgres..."
  printf '%s' "$POSTGRES_PASSWORD" > "$VAR/run/pgpw"
  /usr/lib/postgresql/16/bin/initdb -D "$VAR/pg" -U staffy_copilot --pwfile="$VAR/run/pgpw" \
    --auth=scram-sha-256 -E UTF8 > /dev/null
  rm -f "$VAR/run/pgpw"
fi

exec /usr/bin/supervisord -c /etc/staffy/supervisord.conf
