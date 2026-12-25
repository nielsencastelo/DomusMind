"""T09: painel no Chrome com webcam simulada, desktop e celular. Uso: check_panel.py <pasta das telas>

Requer playwright e o Google Chrome instalado. O Studio roda aqui com câmeras sintéticas e Ollama simulado.
"""

import base64
import json
import json
import math
import struct
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
import testkit as k
import httpx
import uvicorn
from playwright.sync_api import sync_playwright

PORT, out = 18787, Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
s, net = k.s, k.Net()
k.reset(k.config(host="192.168.0.9", username="u", password="p"))
net.patch().start()
s.unknown("9" * 32, "assist")
threading.Thread(target=lambda: uvicorn.run(s.app, port=PORT, log_level="error"), daemon=True).start()
time.sleep(1)
failed = []

# Microfone falso: 1 s de som em "sílabas" e silêncio, em laço. Um tom contínuo seria apagado pelo redutor de ruído. A voz devolvida pelo Gemini falso é um som curto.
folder = tempfile.TemporaryDirectory()
mic = Path(folder.name) / "mic.wav"
with wave.open(str(mic), "wb") as w:
    w.setnchannels(1), w.setsampwidth(2), w.setframerate(48000)
    w.writeframes(b"".join(struct.pack("<h", int(12000 * math.sin(i / 60) * math.sin(i / 3800) ** 2) if 24000 < i < 72000 else 0) for i in range(192000)))
spoken, asked = [], []


def gemini(body):
    parts = body["contents"][0]["parts"]
    if "responseModalities" in body.get("generationConfig", {}):
        spoken.append(parts[0]["text"])
        part = {"inlineData": {"data": base64.b64encode(b"\0\0" * 2400).decode()}}
        return httpx.Response(200, text="data: " + json.dumps({"candidates": [{"content": {"parts": [part]}}]}) + "\n\n")
    elif any(p.get("inline_data", {}).get("mime_type") == "audio/wav" for p in parts):
        part = {"text": "Encerrar conversa." if asked else "O que você vê?"}
    else:
        asked.append([p.get("inline_data", {}).get("mime_type") for p in parts])
        part = {"text": "Vejo uma caixa."}
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [part]}}]})


def check(ok, what):
    print("ok   " if ok else "FALHOU", what)
    if not ok:
        failed.append(what)


def wait(page, js, seconds=10):
    """wait_for_function usa eval, que a CSP do painel bloqueia; aqui a CSP fica ligada."""
    for _ in range(seconds * 10):
        if page.evaluate(js):
            return
        page.wait_for_timeout(100)
    raise TimeoutError(js + " | " + page.inner_text("#talkState") + " | " + page.inner_text("#toast"))


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
                                                       f"--use-file-for-fake-audio-capture={mic}"])
    for name, size in (("desktop", (1280, 900)), ("celular", (390, 844))):
        ctx = browser.new_context(viewport=dict(width=size[0], height=size[1]), permissions=["camera", "microphone"])
        page, errors = ctx.new_page(), []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and errors.append(m.text))
        page.on("dialog", lambda d: d.accept())
        net.missing = ("gemma3:4b",) if name == "desktop" else ()
        page.goto(f"http://localhost:{PORT}/")
        page.fill("#token", s.ADMIN)
        page.click("#auth button")
        page.wait_for_selector("#desk:not([hidden])")
        check(page.evaluate("document.querySelector('nav').scrollWidth <= document.querySelector('nav').clientWidth"),
              f"{name}: menu sem rolagem lateral")
        if name == "desktop":
            page.wait_for_selector("#firstUse:not([hidden])")
            check(page.locator("#firstModel option").all_inner_texts() == ["qwen3.5:4b"], "primeiro uso oferece só modelo com visão")
            page.click("#firstSave")
            page.wait_for_selector("#firstUse", state="hidden")
            check(s.cfg.local == "qwen3.5:4b" and s.cfg.host == "192.168.0.9" and s.cfg.password == "p" and s.cfg.allow_voice,
                  "escolher o modelo mantém o resto da configuração")
        else:
            check(page.is_hidden("#firstUse"), "aviso de modelo não aparece quando está instalado")
        page.select_option("#cameraPick", "esc")
        page.click("#capture")
        page.wait_for_selector("#still:not([hidden])")
        check("simulada" in page.inner_text("#when"), f"{name}: origem simulada visível")
        page.screenshot(path=str(out / f"{name}-simulada.png"), full_page=True)
        page.select_option("#cameraPick", "coz")
        check(page.is_hidden("#still") and page.input_value("#mode") == "text", f"{name}: troca limpa o quadro")
        page.click("#usb")
        page.click("#capture")
        wait(page, "document.querySelector('#video').videoWidth > 0")
        page.evaluate("window.track = document.querySelector('#video').srcObject.getVideoTracks()[0]")
        page.click("#capture")
        page.wait_for_selector("#still:not([hidden])")
        check(page.evaluate("track.readyState") == "ended", f"{name}: trilha da webcam encerrada após a captura")
        page.click("#describe")
        wait(page, "document.querySelector('#feed').innerText.includes('Vejo uma caixa.')")
        check(True, f"{name}: análise da webcam respondida")
        page.click("#talkGo")
        wait(page, "document.querySelector('#talkState').textContent.includes('escolha a voz do Gemini')")
        check(page.inner_text("#talkGo") == "Conversar por voz", f"{name}: conversa explica o que falta configurar")
        before = s.cfg
        page.click("[data-go=assistant]")
        page.fill("[name=gemini]", "k")
        for field in ("text", "vision", "speech"):
            page.select_option(f"[name={field}]", "gemini")
        page.check("[name=allow_cloud]")
        page.uncheck("[name=strict_local]")
        page.locator("[data-view=assistant] .save button").click()
        wait(page, "document.querySelector('#toast').innerText.includes('salva')")
        page.click("[data-go=desk]")
        net.gemini = gemini
        spoken.clear(), asked.clear()
        page.click("#talkGo")
        wait(page, "document.querySelector('#talkState').textContent.includes('Ouvindo')")
        check(page.is_visible("#mics"), f"{name}: escolha de microfone visível")
        page.evaluate("window.voz = mic.getAudioTracks()[0]")
        wait(page, "document.querySelector('#feed').innerText.includes('Vejo uma caixa.') && document.querySelector('#feed').innerText.includes('O que você vê?')", 40)
        wait(page, "document.querySelector('#talkState').textContent.includes('encerrada')", 40)
        check(asked == [[None, "image/jpeg"]] and "Até logo!" in spoken and "Vejo uma caixa." in spoken,
              f"{name}: conversa ouve, vê, responde e encerra por voz")
        check(page.evaluate("voz.readyState") == "ended", f"{name}: microfone desligado ao encerrar")
        page.click("#stop")
        s.cfg = before
        page.evaluate("async () => apply(await api('/settings'))")
        for view in ("desk", "terminals", "assistant", "vision", "automation", "diagnostics", "help"):
            page.click(f"[data-go={view}]")
            if view == "vision":
                page.click("#compareLocal")
                wait(page, "document.querySelector('#compareResult').innerText.includes('caixa')")
            if view == "diagnostics":
                page.click("#diagRun")
                wait(page, "document.querySelector('#layers').children.length === 4")
            if view == "help":
                wait(page, "document.querySelector('#setupSteps').children.length === 5")
            wide = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(wide <= 0, f"{name}: {view} sem rolagem lateral ({wide}px)")
            page.screenshot(path=str(out / f"{name}-{view}.png"), full_page=True)
        if name == "desktop":
            page.click("[data-go=terminals]")
            page.click("#pending button")
            page.fill("#terminalForm [name=name]", "Quarto")
            page.click("#terminalSave")
            wait(page, "document.querySelector('#terminals').innerText.includes('Quarto')")
            check(any(t.origin == "9" * 32 for t in s.cfg.terminals), "cadastro a partir do aparelho pendente")
            page.click("[data-go=assistant]")
            page.check("[name=strict_local]")
            page.locator("[data-view=assistant] .save button").click()
            wait(page, "document.querySelector('#toast').innerText.includes('salva')")
            check(s.cfg.strict_local and len(s.cfg.terminals) == 3 and s.cfg.password == "p", "salvar mantém cadastros e senha")
        check(not errors, f"{name}: sem erro no console {errors[:3]}")
        ctx.close()
    browser.close()
print("FALHOU" if failed else "tudo certo")
sys.exit(bool(failed))
