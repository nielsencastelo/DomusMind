#!/usr/bin/env bash
# Refaz a instalação da KingHost em pasta temporária: virtualenv, criar_env, migrate e domus.wsgi.
# Uso, no WSL: bash tests/kinghost/implantacao.sh   (baixa os pacotes de kinghost/domus/requirements.txt)
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
py="${DM_VENVS:-$HOME/dm11}/kh3.9/bin/python"
export PYTHONDONTWRITEBYTECODE=1
cp -r "$root/kinghost/domus" "$tmp/"; rm -f "$tmp"/domus/.env "$tmp"/domus/dados/*.sqlite3
sed "s#/home/nazaap/apps_wsgi#$tmp#" "$root/kinghost/domus.wsgi" > "$tmp/domus.wsgi"
"$py" -m virtualenv -q "$tmp/env_domus"
"$tmp/env_domus/bin/pip" install -q -r "$tmp/domus/requirements.txt"
cd "$tmp/domus"
../env_domus/bin/python criar_env.py amzn1.ask.skill.teste | grep -q RELAY_TOKEN=
if ../env_domus/bin/python criar_env.py amzn1.ask.skill.teste 2>/dev/null; then echo "FALHOU: .env sobrescrito"; exit 1; fi
[ "$(stat -c %a .env)" = 600 ]
../env_domus/bin/python manage.py migrate -v0
../env_domus/bin/python manage.py check
../env_domus/bin/python manage.py aparelhos
if ../env_domus/bin/pip list 2>/dev/null | grep -i cryptography; then echo "FALHOU: pacote compilado"; exit 1; fi
cd /; base="$("$py" -c 'import sys; print(sys._base_executable)')"
"$base" - "$tmp/domus.wsgi" <<'P'
import io, sys
g = {'__file__': sys.argv[1]}
exec(open(sys.argv[1]).read(), g)
def get(path, method='GET', host='nazaap.com'):
    out = []
    env = {'REQUEST_METHOD': method, 'SCRIPT_NAME': '/domus', 'PATH_INFO': path, 'SERVER_NAME': host, 'SERVER_PORT': '443',
           'HTTP_HOST': host, 'wsgi.url_scheme': 'https', 'wsgi.input': io.BytesIO(b''), 'CONTENT_LENGTH': '0', 'wsgi.errors': sys.stderr}
    body = b''.join(g['application'](env, lambda s, h, e=None: out.append(s)))
    return out[0][:3], body
assert get('/') == ('200', b'Domus no ar.')
assert get('/alexa/', 'POST')[0] == '400' and get('/casa/buscar/', 'POST')[0] == '403'
assert get('/', host='outro.com')[0] == '400'
print('ok  domus.wsgi responde em nazaap.com/domus/, com Python', sys.version.split()[0])
P
