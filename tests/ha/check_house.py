"""Configuração automática contra um Home Assistant de verdade, recém-instalado e só neste computador.

Uso, no WSL: ~/dm11/studio/bin/python tests/ha/check_house.py    (HASS aponta para o programa hass; padrão ~/dm11/casa/bin/hass)
"""

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "studio"))
HASS = os.environ.get("HASS", str(Path.home() / "dm11/casa/bin/hass"))
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORT = s.getsockname()[1]
URL = f"http://127.0.0.1:{PORT}"
CONFIG = f"""
homeassistant:
  name: Casa de teste
http:
  server_host: 127.0.0.1
  server_port: {PORT}
frontend:
config:
logger:
  default: critical
input_boolean:
  luz_teste:
    name: Luz de teste
template:
  - switch:
      - name: Tomada da sala
        unique_id: tomada_sala
        state: "{{{{ is_state('input_boolean.luz_teste', 'on') }}}}"
        turn_on: {{action: input_boolean.turn_on, target: {{entity_id: input_boolean.luz_teste}}}}
        turn_off: {{action: input_boolean.turn_off, target: {{entity_id: input_boolean.luz_teste}}}}
      - name: Portão da garagem
        unique_id: portao
        state: "off"
        turn_on: []
        turn_off: []
"""
import testkit  # noqa: E402

s = testkit.s
s.HA = s.HA_DEFAULT = URL
from fastapi.testclient import TestClient  # noqa: E402
import httpx  # noqa: E402

ui = TestClient(s.app, headers={"Authorization": "Bearer " + s.ADMIN}, base_url="http://127.0.0.1:8787")
PASSWORD = "senha-sintetica-1"


def check(ok, what):
    print("ok   " if ok else "FALHOU", what, flush=True)
    if not ok:
        raise SystemExit(1)


def enter(client_id, redirect):
    """O que a página do Home Assistant faz quando a pessoa digita usuário e senha."""
    with httpx.Client(base_url=URL) as c:
        step = c.post("/auth/login_flow", json=dict(client_id=client_id, handler=["homeassistant", None], redirect_uri=redirect)).json()
        return c.post("/auth/login_flow/" + step["flow_id"], json=dict(client_id=client_id, username="ana", password=PASSWORD)).json()["result"]


def serve(home):
    """Para tests/panel/check_house.py: o painel real, com o Home Assistant real, até a entrada fechar."""
    import threading

    import uvicorn

    async def helper(method, path, timeout=0):
        return [dict(ip="192.168.0.20", name="Ponte da sala", brand="Philips Hue", domain="hue", control=True),
                dict(ip="192.168.0.30", name="Echo", brand="Amazon Echo / Fire TV", domain="", control=False)] if path == "/scan" else {"step": ""}

    s.helper = helper
    for _ in range(240):
        if ui.get("/ha/status").json()["state"] == "new":
            break
        time.sleep(0.5)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(s.app, log_level="error"))
    threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True).start()
    print(f"pronto {sock.getsockname()[1]} {s.ADMIN} {PASSWORD}", flush=True)
    sys.stdin.read()


with tempfile.TemporaryDirectory() as folder:
    (Path(folder) / "configuration.yaml").write_text(CONFIG, encoding="utf8")
    log = open(Path(folder) / "saida.txt", "w")
    home = subprocess.Popen([HASS, "-c", folder], stdout=log, stderr=log)
    try:
        if "--servir" in sys.argv:
            s.finish_setup("ai"), s.finish_setup("webcam")  # o primeiro uso já passou: aqui se testa a casa
            serve(home)
            sys.exit()
        check(ui.get("/ha/status").json()["state"] == "off", "desligado é reconhecido como desligado")
        for _ in range(240):
            if (state := ui.get("/ha/status").json())["state"] != "off" or home.poll() is not None:
                break
            time.sleep(0.5)
        if state["state"] == "off":
            print(Path(folder, "saida.txt").read_text()[-1500:])
        check(state["state"] == "new", "Home Assistant novo é reconhecido")
        check(ui.get("/ha/devices").status_code == 409, "sem acesso, nada é lido")
        r = ui.post("/ha/setup", json=dict(name="Ana", username="ana", password=PASSWORD, time_zone="America/Fortaleza"))
        check(r.status_code == 200 and r.json()["state"] == "ready", f"conta e acesso criados sozinhos ({r.text[:160]})")
        check(PASSWORD not in r.text and s.cfg.ha_token not in ui.get("/settings").text, "senha e token não voltam para a tela")
        check(ui.post("/ha/setup", json=dict(name="Bia", username="bia", password=PASSWORD)).json().get("code") == "ha_exists", "não cria segunda conta de dono")
        code, steps = httpx.get(URL + "/api/onboarding").status_code, httpx.get(URL + "/api/onboarding").text
        check(code == 404 or '"done":false' not in steps.replace(" ", ""), "primeiros passos do Home Assistant concluídos")

        d = ui.get("/ha/devices").json()
        found = {x["name"]: x for x in d["devices"]}
        check({"Luz de teste", "Tomada da sala", "Portão da garagem"} <= set(found), f"lista os aparelhos {sorted(found)}")
        check(found["Portão da garagem"]["careful"] and not found["Tomada da sala"]["careful"], "portão fica marcado para cuidado")
        pick = dict(entity_id=found["Tomada da sala"]["entity_id"], name="Tomada", room="Sala")
        check(ui.post("/ha/authorize", json=dict(items=[dict(pick, entity_id="switch.inventado")])).status_code == 409, "aparelho inexistente é recusado")
        check(not s.cfg.entities and not s.cfg.allow_actions, "recusa não altera nada")
        r = ui.post("/ha/authorize", json=dict(items=[pick])).json()
        check([e["name"] for e in r["entities"]] == ["Tomada"] and s.cfg.allow_actions, "autoriza os escolhidos")
        for _ in range(60):  # logo após iniciar, os aparelhos ainda não têm estado
            if httpx.get(URL + "/api/config", headers={"Authorization": "Bearer " + s.cfg.ha_token}).json()["state"] == "RUNNING":
                break
            time.sleep(0.5)
        said = ui.post("/ask", json=dict(question="Ligue a tomada da sala")).json()["answer"]
        check("ligado" in said, f"liga de verdade no Home Assistant: {said}")

        f = ui.post("/ha/flows", json=dict(domain="group")).json()
        check(f["kind"] == "menu" and any(k == "switch" for k, _ in f["options"]), "integração com menu")
        f = ui.post("/ha/flows/" + f["flow_id"], json=dict(data=dict(next_step_id="switch"))).json()
        names = {x["name"]: x for x in f.get("fields", [])}
        check("name" in names and names["name"]["label"] != "name", f"formulário com nomes traduzidos: {[x['label'] for x in f.get('fields', [])]} ({f['kind']})")
        ui.delete("/ha/flows/" + f["flow_id"])
        check(ui.get("/ha/flows/" + f["flow_id"]).status_code == 404, "cancelar encerra o pedido")
        f = ui.post("/ha/flows", json=dict(domain="moon")).json()
        f = ui.post("/ha/flows/" + f["flow_id"], json={}).json() if f["kind"] == "form" else f
        check(f["kind"] == "done", f"integração simples concluída ({f['kind']})")
        check(ui.post("/ha/flows", json=dict(domain="nao_existe")).json()["code"] == "not_found", "integração inexistente explica")

        # Outro computador, ou depois de apagar o acesso: entra pela página do Home Assistant.
        s.commit(s.cfg.model_copy(update={"ha_token": ""}))
        check(ui.get("/ha/status").json()["state"] == "login", "já configurado pede só a entrada")
        url = httpx.URL(ui.post("/ha/login").json()["url"])
        q = dict(url.params)
        check(q["client_id"] == "http://127.0.0.1:8787/" and q["redirect_uri"].endswith("/ha/return"), "volta para o próprio painel")
        code = enter(q["client_id"], q["redirect_uri"])
        check(ui.post("/ha/connect", json=dict(code=code, state="x" * 30)).status_code == 409, "código sem o pedido desta tela é recusado")
        r = ui.post("/ha/connect", json=dict(code=code, state=q["state"]))
        check(r.status_code == 200 and r.json()["state"] == "ready", f"conectado sem copiar token ({r.text[:120]})")
        check(ui.post("/ha/connect", json=dict(code=code, state=q["state"])).status_code == 409, "pedido usado não vale de novo")
        s.commit(s.cfg.model_copy(update={"ha_token": "vencido"}))
        check(ui.get("/ha/status").json()["state"] == "login", "acesso revogado pede nova entrada")
        check(TestClient(s.app).get("/ha/status").status_code == 403, "sem o token do painel, nada responde")
        print("tudo certo")
    finally:
        home.terminate()
        home.wait(20)
