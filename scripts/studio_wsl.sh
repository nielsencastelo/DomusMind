#!/usr/bin/env bash
# Studio direto no WSL, sem Docker. Chamado por RODAR-WSL.ps1. Ambiente em $DM_VENVS/studio; dados em ~/.local/share/domusmind.
set -euo pipefail
cd "$(dirname "$0")/../studio"
[ -f .env ] || { echo "Falta studio/.env. Rode: python3 studio/setup_studio.py"; exit 1; }
py="${DM_VENVS:-$HOME/dm11}/studio/bin/python"
[ -x "$py" ] || { python3 -m venv "$(dirname "$(dirname "$py")")"; }
"$py" -c "import fastapi, cv2, onnxruntime, cryptography, websockets, tzdata, tokenizers, psycopg" 2>/dev/null || "$py" -m pip install -q -r requirements.txt
"$py" faces.py; "$py" speakers.py; "$py" people.py; "$py" meaning.py
# Banco da memória, em contêiner. Sem Docker, o Studio abre do mesmo jeito, só que sem lembrar.
"$py" setup_studio.py >/dev/null
docker compose -f compose.yaml up -d db >/dev/null 2>&1 || echo "Banco da memória não iniciou: abra o Docker Desktop e ligue o Domus de novo."
# Voz local, só quando pedida: baixa cerca de 850 MB uma vez. Depois, nada é baixado.
if [ "${DM_LOCAL_VOICE:-}" = 1 ]; then
  uv="$(command -v uv || echo "${DM_VENVS:-$HOME/dm11}/uv")"
  "$py" -m pip install -q -r requirements-local.txt 2>/dev/null || "$uv" pip install -q -p "$py" -r requirements-local.txt
  "$py" local_voice.py
fi
export DM_LOCAL_COMMAND='powershell -ExecutionPolicy Bypass -File .\RODAR-WSL.ps1 -Local'
set -a; . <(tr -d '\r' <.env); set +a
windows="$(ip route show default | awk '{print $3; exit}')"
export OLLAMA_URL="http://$windows:11434" HA_URL="http://$windows:8123" DOMUS_URL="http://$windows:8000"
export DB_HOST=127.0.0.1 DB_PORT=5433
export HELPER_URL="http://$windows:8790" HA_BROWSER_URL="http://127.0.0.1:8123"
export DM_HOME="${DM_HOME:-$HOME/.local/share/domusmind}" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$DM_HOME"; chmod 700 "$DM_HOME"
echo "Studio iniciando; dados em $DM_HOME"
echo $$ >"$DM_HOME/studio.pid"
exec "$py" server.py
