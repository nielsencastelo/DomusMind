"""Chrome, o build do Next e o FastAPI com PostgreSQL: memória, sugestões, avisos e acessos. Dados sintéticos, sem casa real.

Uso, com o build de teste descrito em docs/implementacao/testes.md: python -B tests/cx/check_home.py [pasta das capturas]
"""
import json
import os
import sys
import threading
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from check_browser import ROOT, SERVER, process

SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
lock = threading.Lock()


def person(browser, origin, api, name, width, calls):
    context = browser.new_context(viewport=dict(width=width, height=900), timezone_id="America/Fortaleza")
    page = context.new_page()
    page.on("pageerror", lambda e: calls.append(("ERRO", str(e))))

    def route(r):
        req = r.request
        url = urlsplit(req.url)
        if req.url.startswith(origin + "/"):
            return r.continue_()
        if url.netloc != "127.0.0.1:17891":
            calls.append(("FORA", url.netloc))
            return r.abort()
        if "/health" in url.path:
            return r.fulfill(json=dict(services=[], version="test"))
        headers = {k: v for k, v in req.all_headers().items() if k in ("cookie", "origin", "content-type")}
        with lock:
            api.stdin.write(json.dumps(dict(url=req.url, method=req.method, headers=headers, content=req.post_data)) + "\n")
            api.stdin.flush()
            reply = json.loads(api.stdout.readline())
        calls.append((req.method, url.path, reply["status"]))
        r.fulfill(**reply)

    page.route("**/*", route)
    page.goto(origin + "/memory")
    page.fill("input[name=name]", name)
    page.fill("input[name=password]", "uma senha longa")
    page.press("input[name=password]", "Enter")
    expect(page.get_by_role("heading", name="Minhas memórias")).to_be_visible(timeout=10000)
    return context, page


def shot(page, name, width):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (name, width)
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SHOTS / f"{name}-{width}.png"), full_page=True)


def button(scope, name):
    return scope.get_by_role("button", name=name, exact=True)


def check(browser, origin, api, width):
    calls = []
    ana_context, ana = person(browser, origin, api, "Ana", width, calls)
    bia_context, bia = person(browser, origin, api, "Bia", width, calls)

    # Memória: criar, compartilhar com confirmação, isolar, corrigir e esquecer.
    form = ana.locator("form").first
    form.get_by_label("O que lembrar").fill("A reunião da escola é às 9h")
    button(form, "Salvar").click()
    expect(ana.get_by_role("article")).to_have_count(1)
    form = ana.locator("form").first
    form.get_by_label("O que lembrar").fill("O lixo sai na terça")
    form.get_by_label("Quem lê").select_option("shared")
    button(form, "Salvar").click()
    expect(ana.get_by_role("article")).to_have_count(1)
    form.get_by_label("Entendo que").check()
    button(form, "Salvar").click()
    expect(ana.get_by_role("article")).to_have_count(2)
    bia.reload()
    expect(bia.get_by_text("O lixo sai na terça")).to_be_visible()
    assert "reunião" not in bia.content() and bia.get_by_role("button", name="Corrigir").count() == 0
    assert bia.get_by_text("Documentos e memórias comuns").count() == 0
    card = ana.get_by_role("article").filter(has_text="reunião")
    button(card, "Corrigir").click()
    editor = ana.get_by_role("article").filter(has=ana.locator("textarea"))
    editor.get_by_label("O que lembrar").fill("A reunião da escola é às 10h")
    button(editor, "Salvar").click()
    expect(ana.get_by_text("às 10h")).to_be_visible()
    assert "às 9h" not in ana.content()
    shot(ana, "memoria", width)
    for text in ("reunião", "lixo"):
        card = ana.get_by_role("article").filter(has_text=text)
        button(card, "Esquecer").click()
        button(card, "Confirmar").click()
        expect(card).to_have_count(0)
    print(width, "memória: confirmação, isolamento, correção e exclusão")

    # Sugestões: simular, aprovar com clique duplo, versão antiga em outra aba e exportar.
    ana.goto(origin + "/suggestions")
    button(ana, "Procurar sugestões").click()
    card = ana.get_by_role("article").filter(has_text="Apagar a iluminação externa")
    expect(card).to_be_visible()
    button(card, "Simular").click()
    expect(card.get_by_text("Nenhum aparelho foi acionado")).to_be_visible()
    if width == 1280:
        expect(card.get_by_text("Refletor: acesa → apagada")).to_be_visible()
        ana.route("**/decision", lambda r: r.fulfill(status=409, json=dict(code="stale_version", detail="")), times=1)
        button(card, "Aprovar").click()
        expect(card.get_by_text("Isto mudou em outro lugar")).to_be_visible()
        before = len([c for c in calls if c[1].endswith("/decision")])
        button(card, "Aprovar").dblclick()
        expect(card.get_by_text("Aprovação registrada. Nada foi executado.")).to_be_visible()
        assert len([c for c in calls if c[1].endswith("/decision")]) == before + 1
    expect(card.get_by_text("não executou nem instalou")).to_be_visible()
    button(card, "Exportar para revisar").click()
    expect(card.locator("pre")).to_contain_text("initial_state: false")
    dusk = ana.get_by_role("article").filter(has_text="Acender a iluminação externa")
    expect(dusk.get_by_text("pelo menos uma destas luzes estiver apagada")).to_be_visible()
    shot(ana, "sugestoes", width)
    print(width, "sugestões: simulação, clique duplo, aprovação sem execução e exportação")

    # Avisos: sem autorização não liga; prévia não grava.
    alerts = ana.get_by_role("region", name="Avisos")
    if width == 1280:
        alerts.get_by_label("Receber avisos").check()
        button(alerts, "Salvar").click()
        assert not [c for c in calls if c[:2] == ("PUT", "/api/v1/alerts/settings")]
        alerts.get_by_label("Autorizo a leitura").check()
        button(alerts, "Salvar").click()
        expect(alerts.get_by_text("Salvo.")).to_be_visible()
    button(alerts, "Ver prévia").click()
    expect(alerts.get_by_text("Prévia. Nada foi gravado nem enviado.")).to_be_visible()
    expect(alerts.get_by_text("Nenhum aviso.")).to_be_visible()
    sample = dict(id="0" * 32, kind="light_on", message="Refletor <b>ligada</b>", created_at="2026-12-25T17:00:00Z", seen_at=None)
    ana.route("**/api/v1/alerts", lambda r: r.fulfill(json=[sample]))
    ana.route("**/alerts/summary", lambda r: r.fulfill(json=dict(text="Uma luz <b>ligada</b>.", source="local_ai", count=1)))
    ana.reload()
    button(alerts, "Resumir os não lidos").click()
    expect(alerts.get_by_text("Uma luz <b>ligada</b>.")).to_be_visible()  # texto, nunca HTML
    expect(alerts.get_by_text("Resumo feito por IA local")).to_be_visible()
    ana.unroute("**/api/v1/alerts")
    ana.unroute("**/alerts/summary")
    bia.goto(origin + "/suggestions")
    expect(bia.get_by_role("heading", name="Avisos", exact=True)).to_be_visible()
    assert bia.get_by_text("Procurar sugestões").count() == 0
    print(width, "avisos: autorização, prévia e pessoa comum sem sugestões")

    # Terminais e sessões.
    ana.goto(origin + "/account")
    area = ana.get_by_role("region", name="Terminais de voz")
    area.get_by_label("Nome do terminal").fill("Echo da sala")
    area.get_by_label("sala", exact=True).check()
    button(area, "Adicionar").click()
    expect(area.get_by_text("dmt_")).to_be_visible()
    button(area, "Fechar").click()
    assert "dmt_" not in ana.content() and "dmt_" not in ana.evaluate("JSON.stringify(localStorage)")
    card = area.get_by_role("article").filter(has_text="Echo da sala")
    button(card, "Revogar").click()
    button(card, "Confirmar").click()
    expect(card).to_have_count(0)
    expect(ana.get_by_text("esta sessão")).to_be_visible()
    shot(ana, "acessos", width)

    # Histórico sem fonte, ajustes só para quem administra.
    ana.goto(origin + "/history")
    button(ana, "Ligar histórico").click()
    expect(ana.get_by_text("Nenhuma fonte de eventos configurada")).to_be_visible()
    button(ana, "Apagar histórico").click()
    button(ana, "Confirmar").click()
    expect(ana.get_by_text("Histórico apagado.")).to_be_visible()
    shot(ana, "historico", width)
    bia.goto(origin + "/history")
    expect(button(bia, "Consultar")).to_be_visible()
    assert bia.get_by_text("Ajustes do histórico").count() == 0
    bia.goto(origin + "/vision")
    expect(bia.get_by_text("Nenhuma câmera cadastrada.").first).to_be_visible()
    assert bia.get_by_text("Nova câmera").count() == 0
    print(width, "acessos: token uma vez, revogação, ajustes do histórico só para administrador")

    # Avatar desligado por padrão; inglês sem chave solta; permissão perdida no meio.
    ana.goto(origin + "/chat")
    assert ana.locator("svg[data-state]").count() == 0
    ana.get_by_role("combobox", name="Avatar").select_option("still")
    expect(ana.locator("svg[data-state=ready][data-still=true]")).to_be_visible()
    shot(ana, "conversa", width)
    ana.get_by_role("combobox", name="Avatar").select_option("off")
    ana.evaluate("""() => { const s = JSON.parse(localStorage['domusmind-store']); s.state.locale = 'en'; localStorage['domusmind-store'] = JSON.stringify(s); }""")
    ana.goto(origin + "/suggestions")
    expect(ana.get_by_role("heading", name="Automation suggestions")).to_be_visible()
    expect(ana.get_by_text("Approved only")).to_be_visible()
    shot(ana, "suggestions-en", width)
    ana_context.clear_cookies()
    ana.get_by_role("button", name="Simulate", exact=True).first.click()
    expect(ana.locator("input[name=password]")).to_be_visible()
    problems = [c for c in calls if c[0] in ("ERRO", "FORA") or (len(c) == 3 and c[2] >= 500)]
    assert not problems, problems
    print(width, "conversa, idioma e sessão perdida: sem erro de página nem acesso externo")
    ana_context.close()
    bia_context.close()


if __name__ == "__main__":
    folder = Path(os.environ.get("DM_FRONTEND", ROOT / "frontend"))
    with process(["node", "-e", SERVER], folder) as web, sync_playwright() as pw:
        site = next(line.strip() for line in web.stdout if line.startswith("http://"))
        with process(["wsl.exe", "--", "bash", "-c", f"exec ~/dm11/backend/bin/python -B tests/cx/browser_api.py {site} --home"]) as backend:
            assert backend.stdout.readline().strip() == "ready"
            chrome = pw.chromium.launch(channel="chrome")
            for size in (1280, 390):
                check(chrome, site, backend, size)
            chrome.close()
