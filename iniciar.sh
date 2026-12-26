#!/usr/bin/env bash
# Uso: bash iniciar.sh   (com --casa, liga também o Home Assistant para luzes e tomadas)
set -euo pipefail
cd "$(dirname "$0")/studio"
docker info >/dev/null 2>&1 || { echo 'Docker: not running / não está ligado / no está activo. https://docs.docker.com/get-docker/' >&2; exit 1; }
if ! grep -qs '^DB_PASSWORD=' .env; then
  if command -v python3 >/dev/null; then python3 setup_studio.py >/dev/null
  else docker run --rm -u "$(id -u):$(id -g)" -v "$PWD:/work" -w /work python:3.11-slim python setup_studio.py >/dev/null; fi
fi
# Com --local, inclui a voz e a escuta que funcionam sem internet: baixa cerca de 850 MB uma vez.
if [ "${1:-}" = --local ] && ! grep -q '^DM_LOCAL_VOICE=' .env; then printf '\nDM_LOCAL_VOICE=1\n' >> .env; fi
# Com RELAY_URL preenchido em .env, liga também o agente da Alexa.
files=(-f compose.yaml)
if grep -Eq '^RELAY_URL=[^[:space:]]+' .env; then files+=(-f compose.kinghost.yaml); fi
docker compose "${files[@]}" up -d --build
if [ "${1:-}" = --casa ]; then docker compose -f casa/compose.yaml up -d --build; echo 'Home Assistant: http://localhost:8123'; fi
for _ in {1..60}; do
  if curl -fsS http://127.0.0.1:8787/health >/dev/null 2>&1; then
    printf '\nhttp://localhost:8787 (ADMIN_TOKEN: studio/.env)\n'
    exit 0
  fi
  sleep 1
done
echo 'docker compose logs studio' >&2
exit 1
