"""Windows Chrome + Next production build + WSL ASGI. All data synthetic, no home services."""
import json
import os
import sys
import subprocess
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
LIVE = "--history" in sys.argv
FIXTURE = json.loads((ROOT / "docs/implementacao/eventos.exemplo.json").read_text(encoding="utf8"))
SERVER = """
const app = require('next')({dev:false});
app.prepare().then(() => {
  const server = require('http').createServer(app.getRequestHandler());
  server.listen(0,'127.0.0.1',()=>console.log('http://127.0.0.1:'+server.address().port));
});
"""


@contextmanager
def process(cmd, cwd=ROOT):
    child = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             text=True, encoding="utf8", env={**os.environ, "NEXT_TELEMETRY_DISABLED":"1"})
    try:
        yield child
    finally:
        child.stdin.close()
        if cmd[0] == "node":
            child.terminate()
        try:
            child.wait(10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def test(browser, origin, api, width):
    context = browser.new_context(viewport={"width":width, "height":850}, timezone_id="America/Fortaleza")
    page = context.new_page()
    page.clock.set_fixed_time(FIXTURE["relogio"])
    errors, unexpected, delayed = [], [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    mode = "real"

    def route(r):
        req = r.request
        url = urlsplit(req.url)
        if req.url.startswith(origin + "/"):
            return r.continue_()
        if url.netloc != "127.0.0.1:17891" or not url.path.startswith("/api/v1/"):
            unexpected.append(url.netloc)
            return r.abort()
        if "/health" in url.path:
            return r.fulfill(json={"services":[], "version":"test"})
        if "/events" in url.path and mode != "real":
            assert "domus_session=" in req.all_headers().get("cookie","")
            if req.method == "POST":
                assert req.post_data_json == {**FIXTURE["pergunta"], "language": "pt"}
                return r.fulfill(json=FIXTURE["resposta"])
            args = parse_qs(url.query)
            assert args["from"] == ["2026-12-25T15:00:00.000Z"]
            assert args["to"] == ["2026-12-25T17:00:00.000Z"]
            if mode == "delay":
                delayed.append(r)
                return
            if mode == "forbidden":
                return r.fulfill(status=403, json={"code":"forbidden_area"})
            if mode == "offline":
                return r.fulfill(status=503, json={"code":"source_unavailable"})
            if "cursor" in args:
                assert args["cursor"] == ["next"]
                return r.fulfill(json=FIXTURE["lista_vazia_completa"])
            return r.fulfill(json={**FIXTURE[mode], "next_cursor":"next"})
        assert "/auth/" in url.path or "/events" in url.path, url.path
        headers = {k:v for k,v in req.all_headers().items() if k in ("cookie","origin","content-type")}
        data = dict(url=req.url, method=req.method, headers=headers, content=req.post_data)
        api.stdin.write(json.dumps(data) + "\n")
        api.stdin.flush()
        reply = json.loads(api.stdout.readline())
        if LIVE and "/events" in url.path and reply["status"] == 200:
            body = json.loads(reply["body"])
            assert "private_neighbor" not in reply["body"] and "dog" not in reply["body"]
            assert body["coverage"] == "partial"
            rows = body.get("items", body.get("evidence"))
            assert [item["source_event_id"] for item in rows] == ["demo_381"]
            if "answer" in body:
                assert "13h15" in body["answer"] and "incompleto" in body["answer"]
                assert body["interval"] == FIXTURE["resposta"]["interval"]
        r.fulfill(**reply)

    sockets = []

    def chat(ws):
        sockets.append(ws)
        def receive(_):
            if len(sockets) == 1:
                ws.close(code=1008)
            else:
                ws.send(json.dumps({"type":"token","data":"resposta sintética"}))
                ws.send(json.dumps({"type":"done","data":{"intent":"test","provider":"ollama"}}))
        ws.on_message(receive)

    page.route_web_socket("**/*", chat)
    page.route("**/*", route)
    page.goto(origin + "/history")
    page.fill("input[name=name]", "Ana")
    page.fill("input[name=password]", "uma senha longa")
    page.press("input[name=password]", "Enter")
    submit = page.get_by_role("button", name="Consultar", exact=True)
    expect(submit).to_be_visible(timeout=10000)
    assert "domus_session" not in page.evaluate("document.cookie")
    submit.click()
    if LIVE:
        expect(page.locator("summary")).to_contain_text("13:15")
        expect(page.get_by_text("Cobertura parcial")).to_be_visible()
        assert "private_neighbor" not in page.content()
        print(width, "PostgreSQL: duas casas, uma evidência, cobertura parcial, atualização sem duplicata")
    else:
        expect(page.locator("p[role=alert]")).to_contain_text("desligado")
        print(width, "ASGI real: login, cookie HttpOnly, histórico desligado")
    mode = "delay"
    with page.expect_request("**/events?*"):
        submit.click()
    for _ in range(50):
        if delayed:
            break
        page.wait_for_timeout(50)
    assert delayed
    mode = "lista"
    submit.click()
    expect(page.locator("summary")).to_contain_text("13:15")
    assert delayed
    delayed.pop().fulfill(json=FIXTURE["lista_vazia_completa"])
    page.locator("summary").focus()
    page.keyboard.press("Enter")
    expect(page.locator("details p").first).to_contain_text("gato")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_text("Próxima página").click()
    expect(page.get_by_text("Nenhum evento registrado.")).to_be_visible()
    for mode, text in [("lista_vazia_incerta","Não dá para afirmar"),("forbidden","Sem permissão"),("offline","A fonte de eventos está fora do ar")]:
        submit.click()
        expect(page.get_by_text(text)).to_be_visible()
    mode = "real" if LIVE else "lista"
    page.goto(origin + "/chat")
    page.get_by_label("Pergunta sobre eventos").fill(FIXTURE["pergunta"]["question"])
    submit.click()
    expect(page.get_by_text("Cobertura parcial")).to_be_visible()
    expect(page.locator("summary")).to_contain_text("Simulação")
    if LIVE:
        page.locator("summary").click()
        expect(page.get_by_text("13h15",exact=False)).to_be_visible()
        assert "private_neighbor" not in page.content() and "cachorro" not in page.content().lower()
        print(width, "PostgreSQL: chat às 13h15, sem evento da outra casa")
    assert "gato" not in page.evaluate("JSON.stringify(localStorage)")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for text in ("primeiro teste","segundo teste"):
        page.get_by_placeholder("Digite uma mensagem...").fill(text)
        page.get_by_role("button",name="Enviar",exact=True).click()
        if text == "primeiro teste":
            expect(page.get_by_text("Conexão encerrada")).to_be_visible()
            assert len(sockets) == 1
        else:
            expect(page.get_by_text("resposta sintética")).to_be_visible()
            expect(page.get_by_text("Provedor · ollama")).to_be_visible()
            assert len(sockets) == 2
    print(width, "WebSocket simulado: 1008 sem repetição, nova pergunta reconecta")
    print(width,"contrato simulado: data, cobertura, atraso, teclado, paginação e erros")
    mode = "real"
    if width == 1280:
        page.get_by_role("button",name="Sair",exact=True).click()
    else:
        context.clear_cookies()
        submit.click()
    expect(page.locator("input[name=password]")).to_be_visible()
    assert "gato" not in page.content()
    assert not errors and not unexpected, (errors,unexpected)
    print(width, "ASGI real: logout ou cookie perdido, limpeza da tela")
    context.close()


if __name__ == "__main__":
    with process(["node","-e",SERVER],Path(os.environ.get("DM_FRONTEND", ROOT/"frontend"))) as web, sync_playwright() as pw:
        site = next(line.strip() for line in web.stdout if line.startswith("http://"))
        cmd = ["wsl.exe","--","unshare","--user","--map-root-user","--net","bash","-c",
               "exec ~/dm11/backend/bin/python -B tests/cx/browser_api.py " + site]
        if LIVE or (ROOT / "backend/tests/pg.py").exists():
            flags = " --history --measure" if LIVE else " --disabled"
            cmd = ["wsl.exe","--","bash","-c",
                   "exec ~/dm11/backend/bin/python -B tests/cx/browser_api.py " + site + flags]
        with process(cmd) as backend:
            assert backend.stdout.readline().strip() == "ready"
            chrome = pw.chromium.launch(channel="chrome")
            for width in (1280,390):
                test(chrome,site,backend,width)
            chrome.close()
