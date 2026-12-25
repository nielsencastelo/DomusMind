#!/usr/bin/env bash
# Publica a ponte na VPS (Ubuntu ou Debian), como root. Pode ser repetido: não troca senhas já criadas.
# Uso: bash vps.sh domus.seudominio.com amzn1.ask.skill.xxxx
set -euo pipefail
cd "$(dirname "$0")"
site="${1:-}"; skill="${2:-amzn1.ask.skill.pendente}"
[[ "$site" =~ ^[a-z0-9-]+(\.[a-z0-9-]+)+$ ]] || { echo "Uso: bash vps.sh domus.seudominio.com amzn1.ask.skill.xxxx"; exit 1; }
if ! docker compose version >/dev/null 2>&1; then
  apt-get update -q && apt-get install -y -q docker.io docker-compose-v2
fi
if [ ! -f domus/.env ]; then python3 domus/criar_env.py "$skill" "$site"
elif [ -n "${2:-}" ]; then sed -i "s/^DOMUS_SKILL_ID=.*/DOMUS_SKILL_ID=$skill/" domus/.env; fi
sed -i "s/^DOMUS_HOSTS=.*/DOMUS_HOSTS=$site/" domus/.env
echo "DOMUS_SITE=$site" > .env
docker compose -f compose.yaml -f compose.vps.yaml up -d --build
for _ in $(seq 40); do
  if curl -fsS "https://$site/" 2>/dev/null; then echo; echo "Endpoint da skill: https://$site/alexa/"; exit 0; fi
  sleep 3
done
echo "Ainda sem HTTPS. Confira se $site aponta para esta VPS e se as portas 80 e 443 estão abertas."; exit 1
