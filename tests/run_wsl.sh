#!/usr/bin/env bash
# Roda todas as suítes no WSL, em paralelo. Uso: bash tests/run_wsl.sh
# Ambientes em $DM_VENVS (padrão ~/dm11): studio, ha, backend e kh3.9. Veja docs/voice-1.1/VALIDACAO.md.
# Tudo simulado ou sintético: não usa câmera, casa, Ollama nem internet.
set -u
root="$(cd "$(dirname "$0")/.." && pwd)"
envs="${DM_VENVS:-$HOME/dm11}"
logs="$(mktemp -d)"
export PYTHONDONTWRITEBYTECODE=1 STUDIO_PYTHON="$envs/studio/bin/python"
names=()
suite() { # nome pasta comando...
  local name="$1" dir="$2"; shift 2
  names+=("$name")
  ( cd "$root/$dir" && timeout 120 "$@" >"$logs/$name" 2>&1; echo $? >"$logs/$name.code" ) </dev/null &
}
for t in studio policy store v2 lambda faces speakers languages house web chat usage local routines; do suite "studio:$t" studio "$STUDIO_PYTHON" -B "test_$t.py"; done
suite ha . "$envs/ha/bin/python" -m pytest tests/ha -q -p no:cacheprovider -o asyncio_mode=auto --tb=short --show-capture=no
for t in ponte completo; do suite "kinghost:$t" tests/kinghost "$envs/kh3.9/bin/python" -B "test_$t.py"; done
for t in voice_routes auth migration history facts home; do suite "backend:$t" backend "$envs/backend/bin/python" -B -m unittest "tests.test_$t"; done
suite cx . "$envs/backend/bin/python" -B -m unittest discover -s tests/cx
wait
bad=0
for name in "${names[@]}"; do
  code="$(cat "$logs/$name.code")"
  line="$(grep -E '^Ran |passed|failed| skipped' "$logs/$name" | tail -n 1)"
  if [ "$code" = 0 ] && [[ "$line" != *skipped* && "$line" =~ (passed|Ran) ]]; then echo "ok      $name  $line"; else echo "FALHOU  $name  $line"; tail -n 40 "$logs/$name"; bad=1; fi
done
exit $bad
