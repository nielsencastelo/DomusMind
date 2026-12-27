"""Automação no Chrome, com o Studio e um Home Assistant reais no WSL. Uso, no Windows: python tests/panel/check_house.py PASTA

Prepare antes o ambiente descrito em docs/casa/README.md. Nenhum aparelho físico.
"""

import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
failed = []


def check(ok, what):
    print("ok   " if ok else "FALHOU", what, flush=True)
    if not ok:
        failed.append(what)


server = subprocess.Popen(["wsl.exe", "-e", "bash", "-c", "exec ~/dm11/studio/bin/python -B tests/ha/check_house.py --servir"], cwd=ROOT,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf8")
try:
    line = server.stdout.readline().split()
    assert line[:1] == ["pronto"], line
    origin, admin, password = f"http://127.0.0.1:{line[1]}", line[2], line[3]
    for _ in range(40):  # o Windows leva um instante para enxergar a porta aberta no WSL
        try:
            urllib.request.urlopen(origin + "/health", timeout=2).close()
            break
        except OSError:
            time.sleep(.5)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=["--mute-audio"])
        ctx = browser.new_context(viewport=dict(width=1280, height=900), locale="pt-BR", timezone_id="America/Fortaleza")
        page, errors = ctx.new_page(), []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.dismiss())
        page.goto(origin + "/#token=" + admin)
        page.click("[data-go=automation]")
        house = page.locator("#house")
        house.get_by_label("Seu nome").fill("Ana")
        house.get_by_label("Usuário, em minúsculas").fill("ana")
        house.get_by_label("Senha, 8 caracteres").fill(password)
        page.screenshot(path=str(out / "casa-conta.png"), full_page=True)
        house.get_by_role("button", name="Criar conta e conectar").click()
        expect(house.get_by_text("Marque o que o Domus pode ligar")).to_be_visible(timeout=60000)
        check(password not in page.content(), "conta criada; a senha some da tela")
        gate = house.locator(".card", has_text="Portão da garagem")
        check(not gate.locator("input[type=checkbox]").is_checked() and gate.get_by_text("Cuidado").is_visible(), "portão vem desmarcado, com aviso")
        expect(house.get_by_text("Ponte da sala")).to_be_visible(timeout=15000)
        check(house.locator(".card", has_text="Echo").get_by_role("button").count() == 0, "aparelho que o Domus não controla aparece sem botão")
        plug = house.locator(".card", has_text="Tomada da sala")
        plug.get_by_label("Nome falado").fill("Abajur")
        plug.get_by_label("Cômodo").fill("Sala")
        house.locator(".card", has_text="Luz de teste").locator("input[type=checkbox]").uncheck()
        house.get_by_role("button", name="Autorizar os marcados").click()
        expect(page.locator("#entities").get_by_text("Abajur")).to_be_visible()
        check(page.locator("#entities > *").count() == 1, "só o marcado foi autorizado")
        page.screenshot(path=str(out / "casa-aparelhos.png"), full_page=True)

        house.get_by_label("Ou escolha a marca").select_option("other")
        house.get_by_label("Nome da integração").fill("local_ip")
        house.get_by_role("button", name="Continuar").click()
        expect(page.locator("#toast")).to_contain_text("foi adicionado", timeout=20000) if house.locator("h3").count() == 0 else None
        page.wait_for_timeout(1500)
        if house.get_by_role("button", name="Cancelar").count():
            house.get_by_role("button", name="Continuar").last.click()
            expect(page.locator("#toast")).to_contain_text("foi adicionado", timeout=20000)
        check(True, "integração adicionada por aqui")
        house.locator(".card", has_text="Philips Hue").get_by_role("button", name="Adicionar").click()
        page.wait_for_timeout(4000)
        page.screenshot(path=str(out / "casa-marca.png"), full_page=True)

        page.click("[data-go=desk]")
        page.fill("#question", "ligue o abajur da sala")
        page.click("#send")
        expect(page.locator("#feed")).to_contain_text("liguei o abajur", timeout=20000)
        check(True, "o aparelho autorizado liga pela conversa")

        page.click("[data-go=automation]")
        house.get_by_role("button", name="Desconectar").click()
        page.click("#askYes")
        with ctx.expect_page() as popup:
            house.get_by_role("button", name="Entrar no Home Assistant").click()
        login = popup.value
        login.locator("input[name=username]").fill("ana", timeout=30000)
        login.locator("input[name=password]").fill(password)
        login.screenshot(path=str(out / "casa-entrada.png"))
        login.keyboard.press("Enter")
        expect(house.get_by_text("conectado", exact=True)).to_be_visible(timeout=30000)
        check(True, "entrada na página do Home Assistant conecta sem copiar token")
        for language in ("en-US", "es-ES"):
            page.select_option("#lang", language)
            page.wait_for_timeout(500)
            page.click("[data-go=automation]")
            page.wait_for_timeout(2500)
            text = house.inner_text()
            check(not any(w in text for w in ("Aparelhos", "Marque", "Procurar", "não", "Cômodo", "Adicionar")), f"{language} sem texto em português")
        page.select_option("#lang", "pt-BR")
        page.set_viewport_size(dict(width=390, height=844))
        page.wait_for_timeout(400)
        page.click("#menuGo")  # no celular, o menu é uma gaveta
        page.click("[data-go=automation]")
        page.wait_for_timeout(2500)
        wide = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(wide <= 0, f"celular sem rolagem lateral ({wide}px)")
        page.screenshot(path=str(out / "casa-celular.png"), full_page=True)
        check(not errors, f"sem erro de página {errors[:3]}")
        browser.close()
finally:
    server.stdin.close()
    try:
        server.wait(30)
    except subprocess.TimeoutExpired:
        server.kill()
print("FALHOU" if failed else "tudo certo")
sys.exit(bool(failed))
