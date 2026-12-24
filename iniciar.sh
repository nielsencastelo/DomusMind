#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/studio"
python3 setup_studio.py
# Com RELAY_URL preenchido em .env, liga também o agente da Alexa.
files=(-f compose.yaml)
if grep -Eq '^RELAY_URL=[^[:space:]]+' .env; then files+=(-f compose.kinghost.yaml); fi
docker compose "${files[@]}" up -d --build
for i in {1..60}; do
  if curl -fsS http://127.0.0.1:8787/health 2>/dev/null; then
    printf '\nAbra http://localhost:8787 e use ADMIN_TOKEN de studio/.env.\n'
    exit 0
  fi
  sleep 1
done
echo 'Confira docker compose logs studio na pasta studio.' >&2
exit 1
