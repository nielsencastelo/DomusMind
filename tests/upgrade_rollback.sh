#!/usr/bin/env bash
# T01 e T02 com os dois servidores reais: 1.0 grava, 1.1 atualiza, 1.0 volta a ler o backup.
# Uso, no WSL: bash tests/upgrade_rollback.sh   (dados sintéticos; portas 8787 e 8011 livres)
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"; py="${DM_VENVS:-$HOME/dm11}/studio/bin/python"
tmp="$(mktemp -d)"; pid=""
stop() { [ -z "$pid" ] || { kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; pid=""; }; }
trap 'stop; rm -rf "$tmp"' EXIT
repo="${DM_BASE_REPO:-$root}"
git -c safe.directory="$repo" -C "$repo" archive "${DM_BASE:-68876a4}" studio | tar -x -C "$tmp"
mkdir "$tmp/data" "$tmp/new"; cp "$root/studio/setup_studio.py" "$tmp/new/"
"$py" "$tmp/new/setup_studio.py" >/dev/null; before="$(sha256sum < "$tmp/new/.env")"
"$py" "$tmp/new/setup_studio.py" >/dev/null
[ "$before" = "$(sha256sum < "$tmp/new/.env")" ]
echo "ok  segredos gerados uma única vez"
set -a; . "$tmp/new/.env"; set +a
export DB_PASSWORD=  # a volta à 1.0 é por arquivo; com banco, veja docs/studio/banco.md
export DM_HOME="$tmp/data" PYTHONDONTWRITEBYTECODE=1
start() {
  ( cd "$1"; exec "$py" -B server.py ) >"$tmp/log" 2>&1 & pid=$!
  for _ in $(seq 30); do curl -sf localhost:8787/health >/dev/null && return 0; kill -0 "$pid" 2>/dev/null || return 1; sleep .2; done; return 1
}
get() { curl -sf localhost:8787/settings -H "Authorization: Bearer $ADMIN_TOKEN" "$@"; }
start "$tmp/studio"
get -H "content-type: application/json" -d '{"host":"192.168.0.50","username":"u","password":"sintetica","gemini":"falsa","allow_voice":true,"persona":"Teste"}' >"$tmp/a"; stop
cp "$tmp/data/settings.bin" "$tmp/original"
start "$root/studio"
echo "ok  1.1 inicia e responde health com dados da 1.0"
get >"$tmp/b"; stop
"$py" - "$tmp/a" "$tmp/b" <<'P'
import json, sys
a, b = (json.load(open(f)) for f in sys.argv[1:])
assert a["saved"] == b["saved"] and all(b["config"][k] == v for k, v in a["config"].items())
print("ok  campos, permissões e segredos da 1.0 preservados")
P
cmp "$tmp/data/settings.v1.bak" "$tmp/original"
echo "ok  backup cifrado idêntico ao original"
if start "$tmp/studio"; then echo "FALHOU a 1.0 abriu o arquivo da 1.1"; exit 1; fi; stop
echo "ok  sem restaurar o backup, a 1.0 recusa o arquivo novo"
cp "$tmp/data/settings.v1.bak" "$tmp/data/settings.bin"
start "$tmp/studio"; get >"$tmp/c"; stop
cmp "$tmp/a" "$tmp/c"
echo "ok  reversão: a 1.0 lê a configuração original"
