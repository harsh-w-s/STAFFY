#!/usr/bin/env sh
# Creates infra/.env for a server from .env-sample, with NEW random passwords and JWT secret.
# Usage (on the server, inside infra/):   sh new-env.sh staffy-demo.duckdns.org
# Afterwards, open .env and fill in LLM_API_KEY.
set -eu

DOMAIN="${1:?usage: sh new-env.sh your-domain}"
cd "$(dirname "$0")"
[ -f .env ] && { echo ".env already exists; delete it first if you really want a new one."; exit 1; }

# Letters and digits only, so the values are safe inside database URLs.
rand() { openssl rand -base64 96 | tr -dc 'A-Za-z0-9' | cut -c1-"$1"; }

sed \
  -e "s|^PUBLIC_URL=.*|PUBLIC_URL=https://$DOMAIN|" \
  -e "s|^DOMAIN=.*|DOMAIN=$DOMAIN|" \
  -e "s|^MYSQL_ROOT_PASSWORD=.*|MYSQL_ROOT_PASSWORD=$(rand 32)|" \
  -e "s|^MYSQL_PASSWORD=.*|MYSQL_PASSWORD=$(rand 32)|" \
  -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(rand 32)|" \
  -e "s|^JWT_SECRET=.*|JWT_SECRET=$(rand 86)|" \
  -e "s|^CHAT_RATE_LIMIT_PER_HOUR=.*|CHAT_RATE_LIMIT_PER_HOUR=100|" \
  -e "s|^DEMO_PASSWORD=.*|DEMO_PASSWORD=Demo@1234|" \
  .env-sample > .env
chmod 600 .env
echo "Created infra/.env for https://$DOMAIN. Now add your LLM_API_KEY:  nano .env"
