"""T01 no Docker Desktop local com dados temporários, sem portas ou volumes da casa."""

import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1] / "studio"
OVERRIDE = """services:
  studio:
    restart: "no"
    ports: !reset []
    depends_on: !reset []
    environment:
      DB_PASSWORD: ""  # sem banco nesta prova: cadastros em arquivo
    extra_hosts: !reset []
    volumes: !reset []
    tmpfs:
      - /data:uid=10001,gid=10001,mode=0700
    network_mode: none
    healthcheck:
      interval: 2s
"""
PROBE = """
import json, os, urllib.request as u
from pathlib import Path
assert os.getuid() == 10001 and not Path('/srv/.env').exists()
assert {p.name for p in Path('/sys/class/net').iterdir()} == {'lo'}
assert json.load(u.urlopen('http://127.0.0.1:8787/health')) ['ok'] is True
assert b'DomusMind' in u.urlopen('http://127.0.0.1:8787/').read()
def post(url, data, token):
    req = u.Request(url, json.dumps(data).encode(), {
        'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ[token]})
    return json.load(u.urlopen(req, timeout=5))
post('http://127.0.0.1:8787/settings', {'allow_voice':True, 'strict_local':True}, 'ADMIN_TOKEN')
assert Path('/data/settings.bin').stat().st_mode & 0o777 == 0o600
req = u.Request('http://127.0.0.1:8011/v2/ping', headers={'Authorization':'Bearer '+os.environ['ASSIST_TOKEN']})
assert json.load(u.urlopen(req))['ok']
print('OK Docker: loopback, painel, health, configuração cifrada e ponte')
"""


def main():
    project = "dm11test" + secrets.token_hex(6)
    docker = ["docker", "--context", "desktop-linux", "compose", "-p", project]
    with tempfile.TemporaryDirectory(prefix="dm11test-") as folder:
        work = Path(folder)
        for name in ("Dockerfile", ".dockerignore", "requirements.txt", "requirements-local.txt", "compose.yaml",
                     "compose.ha.yaml", "integrations/lambda_function.py", "integrations/pt-BR.json", 
                     *(f"web/{p.name}" for p in (ROOT / "web").iterdir() if p.is_file()), *(p.name for p in ROOT.glob("*.py"))):
            (work / name).parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / name, work / name)
        (work / "test.yaml").write_text(OVERRIDE, encoding="utf8")
        env = dict(os.environ, HA_NETWORK="dm11_test_only")
        for key in ("COMPOSE_FILE", "COMPOSE_PROFILES", "COMPOSE_ENV_FILES", "DOCKER_HOST"):
            env.pop(key, None)
        subprocess.run([sys.executable, "setup_studio.py"], cwd=work, check=True)

        def compose(*args, override="test.yaml"):
            subprocess.run(docker + ["-f", "compose.yaml", "-f", override, *args],
                           cwd=work, env=env, check=True)

        compose("config", "-q", override="compose.ha.yaml")
        compose("config", "-q")
        compose("build", "studio")
        try:
            compose("up", "-d", "--no-build", "--wait", "--wait-timeout", "90", "studio")
            compose("exec", "-T", "studio", "python", "-c", PROBE)
            for suite in ("studio", "policy", "store", "v2", "lambda", "faces", "speakers", "languages", "house", "web", "chat", "usage", "local", "routines", "recall", "seed", "yoosee"):
                compose("exec", "-T", "studio", "python", "-B", f"test_{suite}.py")
        finally:
            compose("down", "--rmi", "local")


if __name__ == "__main__":
    main()
