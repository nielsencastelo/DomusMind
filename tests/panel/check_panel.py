"""T09: painel no Chrome com webcam simulada, desktop e celular. Uso: check_panel.py <pasta das telas> [desktop|celular] [telas|rotinas|pessoas]

Sem o último argumento, roda tudo; separadas, as partes podem rodar ao mesmo tempo.

Requer playwright e o Google Chrome instalado. O Studio roda aqui com câmeras sintéticas e Ollama simulado.
"""

import base64
import json
import socket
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
import faces
import routines
import speakers
from test_faces import Fake, face, vec, ANA
from test_speakers import Fake as FakeVoice
import httpx
import uvicorn
from playwright.sync_api import sync_playwright

listener = socket.socket()
listener.bind(("127.0.0.1", 0))
PORT = listener.getsockname()[1]
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
s, net = k.s, k.Net()
k.reset(k.config(host="192.168.0.9", username="u", password="p"))
s.finish_setup("ai")
engine = Fake()
s.book = faces.Book(s.DATA / "faces.bin", s.vault, engine)
s.voices = speakers.Book(s.DATA / "speakers.bin", s.vault, FakeVoice())
s.plans = routines.Book(s.DATA / "routines.bin", s.vault)


class Looker:
    boxes = []

    def available(self):
        return True

    def find(self, frame):
        return self.boxes


s.looker = Looker()
speakers.MIN_ENROLL = speakers.MIN_SPEECH = 0.4  # o microfone falso só faz 1 s de som
speakers.CLIP = 1  # e o ganho automático do Chrome estoura o tom puro
net.patch().start()
s.unknown("9" * 32, "assist")
s.reachable = lambda host, port: False  # nenhuma câmera RTSP existe aqui
server = uvicorn.Server(uvicorn.Config(s.app, log_level="error"))
threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True).start()
for _ in range(150):
    if server.started:
        break
    time.sleep(0.02)
else:
    raise RuntimeError("Studio de teste não iniciou")
failed = []
PARTS = sys.argv[3:] or ["telas", "janelas", "rotinas", "pessoas"]

# Microfone falso: 1 s de som em "sílabas" e silêncio, em laço. Um tom contínuo seria apagado pelo redutor de ruído. A voz devolvida pelo Gemini falso é um som curto.
folder = tempfile.TemporaryDirectory()
mic = Path(folder.name) / "mic.wav"
with wave.open(str(mic), "wb") as w:
    w.setnchannels(1), w.setsampwidth(2), w.setframerate(48000)
    w.writeframes(b"".join(struct.pack("<h", int(12000 * math.sin(i / 60) * math.sin(i / 3800) ** 2) if 24000 < i < 72000 else 0) for i in range(192000)))
spoken, asked, dictation, overs, speech_seconds = [], [], [], [], [.1]


def gemini(body):
    parts = body["contents"][-1]["parts"]
    if "responseModalities" in body.get("generationConfig", {}):
        spoken.append(parts[0]["text"])
        part = {"inlineData": {"data": base64.b64encode(b"\0\0" * int(24000 * speech_seconds[0])).decode()}}
        return httpx.Response(200, text="data: " + json.dumps({"candidates": [{"content": {"parts": [part]}}]}) + "\n\n")
    elif any(p.get("inline_data", {}).get("mime_type") == "audio/wav" for p in parts):
        overs.append("que dizia" in json.dumps(body.get("systemInstruction", {}), ensure_ascii=False))
        part = {"text": dictation.pop() if dictation else "Encerrar conversa." if asked else "O que você vê?"}
    elif '"look"' in json.dumps(body.get("generationConfig", {})):
        part = {"text": json.dumps({"look": "here", "cameras": []})}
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
    raise TimeoutError(js + " | " + page.inner_text("#voiceStatus") + " | " + page.inner_text("#talkState") + " | " + page.inner_text("#toast"))


def go(page, view):
    """No celular, o menu é uma gaveta: abre antes de escolher a tela."""
    if page.is_visible("#menuGo"):
        page.click("#menuGo")
        page.wait_for_timeout(250)
    page.click(f"[data-go={view}]")


def sure(page, text=None):
    """Confirma na janela do painel. Com texto, preenche o campo dela."""
    page.wait_for_selector("dialog.ask[open]")
    if text:
        page.fill("#askText", text)
    page.click("#askYes")


def more(page, where, label, confirm=True):
    """Ação guardada no menu "⋯" de um cartão."""
    page.click(f"{where} [data-icon=more]")
    page.click(f"{where} .menu button:has-text('{label}')")
    if confirm:
        sure(page)


# Trechos visíveis que têm tradução ou letras só do português e não foram traduzidos.
LEFTOVER = """() => [...document.querySelectorAll('.screen:not([hidden]) *, header *, #toast')].flatMap((e) => [...e.childNodes])
  .filter((n) => n.nodeType === 3 && n.nodeValue.trim() && !n.parentElement.closest('#feed, #lang, [name=language], .say td:first-child, dt'))
  .map((n) => n.nodeValue.trim()).filter((x) => /[ãõ]|ção|ões|\\b(não|você|em|uma|para|da|ainda)\\b/i.test(x) && !/Fogão|Vejo uma caixa|piada|^(Echo|Mesa|Escritório|Cozinha|Câmeras?:|Hikvision)/.test(x))
  .filter((x) => LANG !== 'es-ES' || /[ãõç]|\\b(não|você|em|uma|da|ainda)\\b/i.test(x))"""


def check_faces(page, name):
    def start():
        check(not page.is_checked("#faceConsent") and page.is_disabled("#faceStart"), f"{name}: autorização em branco")
        page.fill("#faceName", "Ana")
        page.check("#faceConsent")
        page.click("#faceStart")
        wait(page, "faceVideo.videoWidth > 0")
        page.evaluate("window.ftrack = faceVideo.srcObject.getVideoTracks()[0]")

    def save():
        for n in range(1, 4):
            page.click("#faceSnap")
            wait(page, f"faceCount.textContent.startsWith('{n} /')")
        page.click("#faceSave")
        wait(page, "faceList.textContent.includes('Ana')")
        check(page.evaluate("ftrack.readyState === 'ended' && !faceName.value && !faceConsent.checked"),
              f"{name}: cadastro libera câmera e formulário")

    engine.queue = [[]] + [[face(vec(ANA))] for _ in range(25)]
    go(page, "desk")
    page.uncheck("#talk")
    page.fill("#question", "cadastre meu rosto")
    page.click("#send")
    page.wait_for_selector("#faceOn")
    check(page.is_disabled("#faceAdd") and not page.is_checked("#faceCloud"), f"{name}: pedido só abre a tela")
    page.check("#faceOn")
    page.click("#faceAdd")
    start()
    page.click("#faceSnap")
    wait(page, "faceStatus.textContent.includes('Não encontrei')")
    check(page.is_disabled("#faceSave") and page.inner_text("#faceCount").startswith("0"), f"{name}: recusa explica e não conta")
    save()
    go(page, "desk")
    page.click("#usb")
    page.click("#capture")
    wait(page, "document.querySelector('#video').videoWidth > 0")
    page.click("#capture")
    page.wait_for_selector("#still:not([hidden])")
    page.fill("#question", "quem sou eu?")
    page.click("#send")
    wait(page, "feed.textContent.includes('Parece ser Ana')")
    check(page.evaluate("!JSON.stringify(localStorage).includes('Ana')"), f"{name}: reconhecimento sem nome persistido no navegador")
    go(page, "vision")
    page.click("#faceList button:has-text('Renomear')")
    sure(page, "Aninha")
    wait(page, "faceList.textContent.includes('Aninha')")
    page.click("#faceList button:has-text('Refazer')")
    sure(page)
    start()
    save()
    page.click("#faceAdd")
    start()
    page.click("#faceCancel")
    check(page.evaluate("ftrack.readyState === 'ended'"), f"{name}: cancelar libera câmera")
    page.click("#faceAdd")
    start()
    go(page, "desk")
    check(page.evaluate("ftrack.readyState === 'ended' && !faceList.textContent"), f"{name}: navegar libera câmera e lista")
    go(page, "vision")
    page.uncheck("#faceOn")
    wait(page, "faceOn.disabled === false && !faceOn.checked && faceAdd.disabled")
    more(page, "#faceList", "Apagar")
    wait(page, "faceList.textContent.includes('Nenhuma')")
    page.check("#faceOn")
    page.click("#faceAdd")
    start()
    save()
    page.click("#faceWipe")
    sure(page)
    wait(page, "!faceOn.checked && faceList.textContent.includes('Nenhuma')")
    check(not s.book.enabled, f"{name}: apagar todos desliga o recurso")


def check_meet(page, name, dictation):
    engine.queue = []
    go(page, "desk")
    wait(page, "!meetBox.hidden && meetNow.disabled")
    check(not page.is_checked("#meetAuto"), f"{name}: cumprimento automático desligado de fábrica")
    page.click("#meetSteps button:has-text('Cadastrar meu rosto')")
    wait(page, "!faceForm.hidden && faceOn.checked")
    check(not page.is_checked("#faceConsent"), f"{name}: atalho do rosto abre o cadastro, sem autorização marcada")
    page.fill("#faceName", "Ana")
    page.check("#faceConsent")
    page.click("#faceStart")
    wait(page, "faceVideo.videoWidth > 0")
    engine.queue = [[face(vec(ANA))] for _ in range(40)]
    for n in range(1, 4):
        page.click("#faceSnap")
        wait(page, f"faceCount.textContent.startsWith('{n} /')")
    page.click("#faceSave")
    wait(page, "!desk.hidden && meetSteps.textContent.includes('Cadastrados: Ana') && !meetNow.disabled")
    before = len(net.calls)
    page.click("#meetNow")
    wait(page, "/^(Bom dia|Boa tarde|Boa noite), Ana!$/.test(meetStatus.textContent) && meetNow.textContent === 'Me reconheça agora'", 20)
    check(len(net.calls) == before, f"{name}: saudação pelo rosto, com o nome, sem sair do computador")
    check(page.evaluate("said.length === 1 && said[0][0].endsWith('Ana!') && said[0][1] === 'Microsoft Maria'"), f"{name}: saudação falada uma vez, com a voz feminina deste computador")
    page.screenshot(path=str(out / f"{name}-saudacao.png"), full_page=True)
    engine.queue = [[] for _ in range(9)]
    page.click("#meetNow")
    wait(page, "meetStatus.textContent.includes('Não reconheci')", 20)
    check(True, f"{name}: sem rosto, não inventa nome")
    engine.queue = [[face(vec(ANA))] for _ in range(9)]
    page.check("#meetAuto")
    page.reload()  # o acesso continua nesta aba
    wait(page, "!meetBox.hidden && meetAuto.checked")
    page.wait_for_timeout(800)
    check(page.evaluate("!meetStatus.textContent && !said.length"), f"{name}: recarregar a página não repete a saudação")
    page.evaluate("localStorage.removeItem('domus_met')")
    page.reload()
    wait(page, "meetStatus.textContent.endsWith(', Ana!')", 20)
    check(page.evaluate("!JSON.stringify(localStorage).includes('Ana')"), f"{name}: cumprimenta ao abrir, sem guardar o nome no navegador")
    page.uncheck("#meetAuto")
    engine.queue = [[] for _ in range(9)]
    page.click("#meetSteps button:has-text('Cadastrar minha voz')")
    wait(page, "!voiceForm.hidden")
    page.fill("#voiceName", "Bia")
    page.check("#voiceConsent")
    for n in (1, 2, 3):
        page.click("#voiceRecord")
        wait(page, f"voiceCount.textContent.startsWith('{n} /') && !voiceRecord.disabled", 20)
    page.click("#voiceSave")
    wait(page, "!desk.hidden && meetSteps.textContent.includes('Cadastrados: Bia')")
    page.click("#meetNow")
    wait(page, "meetStatus.textContent.endsWith(', Bia!')", 30)
    check(True, f"{name}: sem rosto conhecido, reconhece e cumprimenta pela voz")
    engine.queue = [[] for _ in range(9)]
    page.click("#meetNow")
    go(page, "help")
    page.wait_for_timeout(500)
    check(page.evaluate("mic === null && meetNow.textContent === 'Me reconheça agora'"), f"{name}: sair da Central interrompe o reconhecimento")
    # Conversa falada: cumprimenta pelo rosto ao abrir e, quando outra pessoa fala, pela voz.
    before = s.cfg
    s.cfg = k.config(**{**before.model_dump(), "speech": "gemini", "gemini": "g" * 30, "text": "gemini", "vision": "gemini", "allow_cloud": True, "strict_local": False})
    go(page, "desk")
    page.evaluate("async () => apply(await api('/settings'))")
    engine.queue = [[face(vec(ANA))] for _ in range(60)]
    dictation.append("Qual é a capital da França?")
    spoken.clear()
    page.click("#talkGo")
    wait(page, "feed.textContent.includes(', Ana! Pode falar.')", 20)
    wait(page, "feed.textContent.includes(', Bia!')", 40)
    wait(page, "talkState.textContent.includes('encerrada')", 60)
    check(not any(n in " ".join(spoken) for n in ("Ana", "Bia")) and "Vejo uma caixa." in spoken,
          f"{name}: conversa cumprimenta pelo rosto e pela voz, sem mandar os nomes ao Google")
    page.click("#stop")
    # Com o nome autorizado, tudo sai na voz do Gemini, inclusive "quem sou eu?".
    s.book.commit(cloud_name=True), s.voices.commit(cloud_name=True)
    page.evaluate("async () => { await meetPanel.refresh(); said.length = 0; }")
    spoken.clear()
    engine.queue = [[face(vec(ANA))] for _ in range(9)]
    page.click("#meetNow")
    wait(page, "meetStatus.textContent.endsWith(', Ana!') && meetNow.textContent === 'Me reconheça agora'", 20)
    page.evaluate("meetStatus.textContent = ''")
    page.click("#meetVoice")
    wait(page, "meetStatus.textContent.endsWith(', Bia!') && !meetVoice.disabled", 30)
    page.evaluate("async () => { await facePanel.speak({answer: 'Você parece ser Ana.', model: 'rostos'}); }")
    check(len(spoken) == 3 and "Ana!" in spoken[0] and "Bia!" in spoken[1] and page.evaluate("!said.length"),
          f"{name}: nome autorizado fala tudo na voz do Gemini; botão só de voz ignora o rosto")
    # Quem fala em inglês é cumprimentado e respondido em inglês; a tela continua em português.
    engine.queue = []
    s.contexts.clear()
    spoken.clear()
    dictation.append("What is the capital of France?")
    page.click("#talkGo")
    wait(page, "/Good (morning|afternoon|evening), Bia!/.test(feed.textContent)", 60)
    wait(page, "talkState.textContent.includes('encerrada')", 60)
    check(any(x.startswith("Good ") for x in spoken) and page.inner_text("#talkGo") == "Conversar por voz", f"{name}: conversa segue o idioma de quem fala")
    page.click("#stop")
    s.cfg = before
    page.evaluate("async () => apply(await api('/settings'))")
    engine.queue = []
    s.book.wipe(), s.voices.wipe()


def check_local(page, name):
    before = {f: getattr(s.cfg, f) for f in s.CHOICES}
    go(page, "assistant")
    wait(page, "modeReady.children.length > 3")
    check(page.is_visible("#modeReady code"), f"{name}: modo local mostra o que falta instalar")
    page.click("#modeLocal")
    wait(page, "modeStatus.textContent.includes('Nada sai deste computador')")
    page.screenshot(path=str(out / f"{name}-local.png"), full_page=True)
    go(page, "desk")
    check(page.is_visible("#modeTag") and s.local_mode(), f"{name}: Central avisa que está no modo local")
    page.click("#mic")
    wait(page, "toast.textContent.includes('Falta instalar a voz local')")
    go(page, "assistant")
    page.click("#modeCloud")
    wait(page, "modeStatus.textContent.includes('Suas escolhas voltaram')")
    check({f: getattr(s.cfg, f) for f in s.CHOICES} == before, f"{name}: sair do modo local devolve as escolhas")


def check_output(page, name):
    go(page, "desk")
    page.evaluate("soundBox.open = true")
    page.click("#outputTest")
    wait(page, "!outputs.hidden && outputs.options.length > 1")
    choice = page.evaluate("outputs.options[1].value")
    page.select_option("#outputs", choice)
    wait(page, f"audio.sinkId === '{choice}'")
    page.evaluate("async () => { await openMic(); closeMic(); }")
    check(page.evaluate("audio.sinkId") == choice == page.input_value("#outputs"), f"{name}: saída de som escolhida continua valendo")
    page.evaluate("localStorage.setItem('domus_output', 'sumiu')")
    page.click("#outputTest")
    wait(page, "audio.sinkId === '' && toast.textContent.includes('não está disponível')")
    check(page.input_value("#outputs") == "", f"{name}: saída ausente volta para a padrão, com aviso")


def check_talk_over(page, name):
    """Falar por cima da voz: barulho não corta, "para de falar" corta. E a conversa continua em outra tela."""
    overs.clear(), asked.clear(), spoken.clear()
    dictation[:] = ["Encerrar conversa.", "Domus, para de falar.", "VAZIO", "Conte uma piada."]
    page.evaluate("window.froze = 0; window.realHold = hold; hold = () => { froze++; realHold(); }; 0")
    speech_seconds[0] = .1
    page.click("#talkGo")
    wait(page, "document.querySelector('#talkState').textContent.includes('Ouvindo')", 20)
    speech_seconds[0] = 30
    go(page, "routines")
    check(page.evaluate("!!talking && mic.active && !!stream && !el('talkBar').hidden"), f"{name}: a conversa continua em outra tela, com o aviso à vista")
    page.screenshot(path=str(out / f"{name}-conversa-em-outra-tela.png"))
    wait(page, "feed.textContent.includes('Conte uma piada.') && !talkBarHush.hidden", 40)
    began = time.time()
    wait(page, "feed.textContent.includes('para de falar')", 25)
    took = time.time() - began
    check(overs[:3] == [False, True, True] and page.evaluate("froze") == 2 and len(asked) == 1 and page.evaluate("audio.state === 'running'"),
          f"{name}: interrompe a fala de 30 s em {took:.0f} s; barulho só pausa {overs} {page.evaluate('[froze, audio.state]')} {len(asked)}")
    wait(page, "!talking && el('talkBar').hidden && !stream && !mic", 40)
    check(True, f"{name}: encerrar por voz em outra tela desliga microfone e webcam")
    speech_seconds[0] = 30
    go(page, "desk")
    dictation[:] = ["Encerrar conversa."] * 3
    page.click("#talkGo")
    wait(page, "!talkHush.hidden", 20)
    page.keyboard.press("Escape")
    wait(page, "talkHush.hidden && document.querySelector('#talkState').textContent.includes('Ouvindo')", 10)
    page.click("#talkGo")
    check(page.evaluate("!talking && !mic"), f"{name}: a tecla Esc cala a voz")
    speech_seconds[0] = .1
    dictation.clear()


def check_routine_talk(page, name):
    """Na conversa: a lista aparece com a resposta, dá para apagar e editar por ela, e só a última fica."""
    s.plans.save(routines.Routine(name="Regar <b>plantas</b>", trigger=dict(type="time", at="07:00"), actions=[dict(type="say", text="Regue as plantas.")]))
    s.plans.save(routines.Routine(name="Lixo", trigger=dict(type="time", at="20:00"), actions=[dict(type="say", text="Leve o lixo.")]))
    shown = """facePanel.reply({provider: 'casa', model: 'rotinas', seconds: 0, answer: 'Suas rotinas', routines: true})"""
    page.evaluate(shown), page.evaluate(shown)
    wait(page, "document.querySelectorAll('#feed .routines').length === 1 && document.querySelectorAll('#feed .routines .card').length === 2")
    check("<b>plantas</b>" in page.inner_text("#feed .routines"), f"{name}: a conversa mostra uma lista só, com os nomes como texto")
    page.screenshot(path=str(out / f"{name}-rotinas-conversa.png"), full_page=True)
    page.click("#feed .routines .card:has-text('Lixo') button:has-text('Pausar')")
    wait(page, "document.querySelector('#feed .routines').innerText.toLowerCase().includes('pausada')")
    more(page, "#feed .routines .card:has-text('Lixo')", "Apagar rotina")
    wait(page, "document.querySelectorAll('#feed .routines .card').length === 1")
    check([r.name for r in s.plans.data.routines] == ["Regar <b>plantas</b>"], f"{name}: apaga pela lista da conversa")
    page.click("#feed .routines button:has-text('Editar')")
    wait(page, "!document.querySelector('[data-view=routines]').hidden && !!document.querySelector('#routinePanel form')")
    page.select_option("#routinePanel form label:has-text('Quando') select", "sees")
    page.fill("#routinePanel form label:has-text('mostrar') input", "a planta está murcha")
    page.fill("#routinePanel form label:has-text('Segundos entre') input", "40")
    page.click("#routinePanel form button:has-text('Salvar rotina')")
    wait(page, "el('routinePanel').innerText.includes('murcha')")
    check(s.plans.data.routines[0].trigger.every == 40, f"{name}: intervalo entre olhadas mudado na tela")
    s.plans.drop(s.plans.data.routines[0].id)
    go(page, "desk")


def check_routines(page, name):
    """Criar, editar, vigiar com duas webcams, alarme e os microfones da casa."""
    go(page, "routines")
    page.click("#routinePanel button:has-text('Nova rotina')")
    page.fill("#routinePanel form input[required]", "Olho no pai")
    check(page.is_hidden("#routinePanel form label:has-text('Como chamar')"), f"{name}: sem rosto escolhido, a rotina não promete saber quem é")
    page.fill("#routinePanel form label:has-text('Segundos sem ver') input", "5")
    page.screenshot(path=str(out / f"{name}-rotina-edicao.png"), full_page=True)
    page.click("#routinePanel form button:has-text('Salvar rotina')")
    wait(page, "el('routinePanel').innerText.includes('Olho no pai')")
    page.click("#routinePanel .cards button:has-text('Editar')")
    page.fill("#routinePanel form input[required]", "Cuidar do pai")
    page.click("#routinePanel form button:has-text('Salvar rotina')")
    wait(page, "el('routinePanel').innerText.includes('Cuidar do pai')")
    check(len(s.plans.data.routines) == 1 and s.plans.data.routines[0].trigger.wait == 5, f"{name}: rotina criada e editada na tela")
    page.click("#routinePanel button:has-text('Mostrar câmeras')")
    wait(page, "el('routinePanel').querySelectorAll('.fields input[type=checkbox]').length === 2")
    for box in page.locator("#routinePanel .fields input[type=checkbox]").all():
        box.check()
    s.looker.boxes = [[.3, .2, .25, .7]]
    page.click("#routinePanel button:has-text('Começar a vigiar')")
    wait(page, "el('routinePanel').querySelectorAll('.eyes video').length === 2 && [...el('routinePanel').querySelectorAll('.eyes .meta')].every((x) => x.textContent.startsWith('1 '))")
    check(len(s.watch) == 2 and "2" in page.inner_text("#watchTag"), f"{name}: duas câmeras vigiam ao mesmo tempo")
    page.screenshot(path=str(out / f"{name}-rotina-vigia.png"), full_page=True)
    page.wait_for_timeout(3000)
    s.looker.boxes = []
    page.wait_for_selector("#alarm", timeout=25000)
    page.screenshot(path=str(out / f"{name}-alarme.png"))
    check("saiu da vista" in page.inner_text("#alarm"), f"{name}: saída vira alarme na tela: {page.inner_text('#alarm p')}")
    wait(page, "said.some((x) => x[0].includes('saiu'))")
    page.click("#alarm button")
    wait(page, "!document.querySelector('#alarm')")
    page.click("#routinePanel button:has-text('Parar de vigiar')")
    wait(page, "watchTag.hidden && !el('routinePanel').querySelector('video')")
    # Câmera parada: escrita e dita uma vez, sem o alarme que repete.
    page.evaluate("said.length = 0")
    s.plans.alert("lost", "Parei de ver a câmera “Teste”.")
    wait(page, "said.some((x) => x[0].includes('Teste'))")
    page.wait_for_timeout(3500)
    check(page.evaluate("said.filter((x) => x[0].includes('Teste')).length === 1 && !document.querySelector('#alarm')") and s.plans.data.alerts[-1].seen, f"{name}: câmera parada é dita uma vez, sem alarme")
    more(page, "#routinePanel .cards", "Apagar rotina")
    wait(page, "el('routinePanel').innerText.includes('Nenhuma rotina ainda')")
    go(page, "desk")
    check_routine_talk(page, name)
    page.evaluate("soundBox.open = true")
    page.click("#earsOpen")
    wait(page, "el('ears').querySelectorAll('input[type=checkbox]').length >= 2")
    for n, room in enumerate(("Sala", "Escritório")):
        page.locator("#ears input[type=checkbox]").nth(n).check()
        page.locator("#ears input:not([type=checkbox])").nth(n).fill(room)
        page.locator("#ears input:not([type=checkbox])").nth(n).blur()
    page.screenshot(path=str(out / f"{name}-microfones.png"), full_page=True)
    heard = page.evaluate("""async () => {
      await openMic([...mics.options].find((x) => x.value === earsSaved()[0].id)?.value ?? earsSaved()[0].id, true);
      const extra = ears.length, tracks = [mic, ...ears.map((x) => x.stream)].flatMap((x) => x.getTracks());
      const wav = await record(() => true, 9000), where = place;
      closeMic();
      return {extra, size: wav.length ?? wav.size, where, off: tracks.every((x) => x.readyState === 'ended')};
    }""")
    check(heard["extra"] >= 1 and heard["size"] and heard["where"] in ("Sala", "Escritório") and heard["off"], f"{name}: vários microfones ouvem, um é escolhido e todos desligam {heard}")
    page.evaluate("localStorage.removeItem('domus_ears'); place = ''; said.length = 0")
    page.evaluate("soundBox.open = true")
    page.click("#earsOpen")


def check_memory(page, name):
    """Memória: criar, editar, apagar, retenção e conversas, com texto da pessoa mostrado sem virar HTML."""
    go(page, "memory")
    page.click("#memoryPanel button:has-text('Nova memória')")
    page.fill("#memoryPanel form input", "Gosta da <b>luz</b> fraca")
    page.click("#memoryPanel form button:has-text('Salvar memória')")
    wait(page, "memoryPanel.innerText.includes('Gosta da <b>luz</b> fraca')")
    page.click("#memoryPanel button:has-text('Editar')")
    page.fill("#memoryPanel form input", "Gosta da luz bem fraca à noite")
    page.click("#memoryPanel form button:has-text('Salvar memória')")
    wait(page, "memoryPanel.innerText.includes('bem fraca')")
    check(len(s.diary.data.facts) == 1, f"{name}: memória criada e editada na tela")
    for i in range(3):
        s.diary.see("webcam", 1, ["Ana"], time.time() - 200 + i * 20)
    go(page, "memory")
    wait(page, "memoryPanel.innerText.includes('1 pessoa')")
    page.click("#learn")
    for _ in range(50):
        if not s.diary.data.learn:
            break
        page.wait_for_timeout(100)
    check(s.diary.data.keep_talks and not s.diary.data.learn, f"{name}: aprender sozinho desliga sem mexer no resto")
    page.wait_for_timeout(300)
    page.screenshot(path=str(out / f"{name}-memoria.png"), full_page=True)
    s.diary.log("painel-1", "liga a <b>luz</b>", "Pronto, liguei a luz.")
    s.diary.log("painel-1", "que horas são?", "Dez horas.")
    page.fill("#logFind", "liguei")
    page.click("#memoryPanel form button:has-text('Procurar')")
    wait(page, "memoryPanel.innerText.includes('liga a <b>luz</b>') && !memoryPanel.innerText.includes('Dez horas')")
    with page.expect_download() as sheet:
        page.click("#memoryPanel button:has-text('Baixar planilha')")
    check("Pronto, liguei a luz." in Path(sheet.value.path()).read_text(encoding="utf-8-sig"), f"{name}: histórico procurado na tela e baixado em planilha")
    page.screenshot(path=str(out / f"{name}-historico.png"), full_page=True)
    page.click("#memoryPanel button:has-text('Apagar todas as memórias')")
    sure(page)
    wait(page, "memoryPanel.innerText.includes('Nenhuma memória ainda')")
    page.click("#memoryPanel button:has-text('Apagar acontecimentos')")
    sure(page)
    wait(page, "memoryPanel.innerText.includes('Nada registrado')")
    page.click("#learn")
    for _ in range(50):
        if s.diary.data.learn:
            break
        page.wait_for_timeout(100)


def check_voices(page, name, talk):
    def record(n):
        page.click("#voiceRecord")
        wait(page, "voiceStatus.textContent.includes('Ouvindo')")
        page.evaluate("window.vtrack = mic.getAudioTracks()[0]")
        wait(page, f"voiceCount.textContent.startsWith('{n} /') && !voiceRecord.disabled", 20)

    outside = lambda: [c[0] for c in net.calls if c[0] not in ("localhost", "127.0.0.1")]
    before = len(outside())
    go(page, "desk")
    page.fill("#question", "cadastre minha voz")
    page.click("#send")
    wait(page, "document.activeElement.id === 'voiceTitle' && !voiceSettings.hidden")
    check(page.is_disabled("#voiceAdd") and not page.is_checked("#voiceOn") and not page.is_checked("#voiceCloud"), f"{name}: pedido só abre a tela de vozes, desligada")
    page.check("#voiceOn")
    page.click("#voiceAdd")
    page.fill("#voiceName", "Ana")
    check(not page.is_checked("#voiceConsent") and page.is_disabled("#voiceRecord"), f"{name}: voz com autorização em branco")
    page.check("#voiceConsent")
    for n in (1, 2, 3):
        record(n)
    check(page.evaluate("vtrack.readyState") == "ended", f"{name}: microfone desligado após gravar")
    page.click("#voiceSave")
    wait(page, "voiceList.textContent.includes('Ana')")
    page.screenshot(path=str(out / f"{name}-vozes.png"), full_page=True)
    page.click("#voiceTry")
    wait(page, "voiceStatus.textContent.includes('Parece ser Ana')", 20)
    check(len(outside()) == before, f"{name}: cadastro e teste de voz não saem do computador")
    page.click("#voiceAdd")
    page.fill("#voiceName", "Bia")
    page.check("#voiceConsent")
    page.click("#voiceRecord")
    wait(page, "voiceStatus.textContent.includes('Ouvindo')")
    page.evaluate("window.vtrack = mic.getAudioTracks()[0]")
    go(page, "desk")
    check(page.evaluate("vtrack.readyState === 'ended' && !voiceList.textContent && voiceForm.hidden"), f"{name}: sair da tela desliga o microfone e descarta")
    before = s.cfg
    s.cfg = k.config(**{**before.model_dump(), "speech": "gemini", "gemini": "g" * 30, "text": "gemini", "vision": "gemini", "allow_cloud": True, "strict_local": False})
    page.evaluate("async () => apply(await api('/settings'))")
    talk.append("Quem está falando?")
    page.click("#mic")
    wait(page, "question.value === 'Quem está falando?'", 20)
    page.click("#send")
    wait(page, "feed.textContent.includes('Pela voz, parece ser Ana.')")
    check(page.evaluate("!JSON.stringify(localStorage).includes('Ana')"), f"{name}: voz reconhecida, sem nome guardado no navegador")
    s.cfg = before
    page.evaluate("async () => apply(await api('/settings'))")
    go(page, "assistant")
    wait(page, "voiceList.textContent.includes('Ana')")
    wide = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check(wide <= 0, f"{name}: tela de vozes sem rolagem lateral ({wide}px)")
    page.click("#voiceWipe")
    sure(page)
    wait(page, "!voiceOn.checked && voiceList.textContent.includes('Nenhuma')")
    check(not s.voices.enabled, f"{name}: apagar todas desliga o recurso de voz")


def check_first_use(page, name):
    """Sistema novo: só a etapa que falta aparece, e as outras telas esperam."""
    before = s.cfg
    draw = "async () => { render(await api('/registry')); await firstUse(); }"
    go(page, "desk")
    s.SETUP_FILE.unlink(missing_ok=True)
    s.cfg = s.Config()
    page.evaluate(draw)
    check(page.is_visible("#geminiForm") and not page.is_visible("nav button >> nth=0") and not page.is_visible("#talkGo") and not page.is_visible("#firstCamera"), f"{name}: sistema novo pede primeiro a IA e mais nada")
    s.finish_setup("ai")
    page.evaluate(draw)
    check(page.is_visible("#firstCamera") and not page.is_visible("nav button >> nth=0") and not page.is_visible("#talkGo"), f"{name}: depois, pede a câmera")
    page.select_option("#firstCameraForm [name=brand]", "yoosee")
    check(page.input_value("#firstCameraForm [name=path]") == "/onvif2" and "NVR" in page.inner_text("#firstCameraForm [data-help]"), f"{name}: a marca preenche o caminho e explica")
    page.screenshot(path=str(out / f"{name}-primeira-camera.png"), full_page=True)
    for field, value in dict(host="192.168.0.77", name="Portão", room="Garagem", password="x").items():
        page.fill(f"#firstCameraForm [name={field}]", value)
    page.click("#firstCameraSave")
    wait(page, "firstCameraStatus.textContent.includes('não responde na rede') && !firstCameraGo.hidden")
    check([(c.name, c.path) for c in s.cfg.cameras] == [("Portão", "/onvif2")] and page.is_visible("#firstCamera"), f"{name}: câmera salva, e o motivo de não abrir fica na tela")
    page.click("#firstCameraGo")
    wait(page, "firstCamera.hidden && document.querySelector('nav button').offsetHeight > 0")
    check(not page.input_value("#firstCameraForm [name=password]") and page.is_visible("#talkGo"), f"{name}: com IA e câmera, o painel abre")
    s.cfg = before.model_copy(update=dict(cameras=[], host=""))
    page.evaluate(draw)
    page.click("#firstCameraSkip")
    wait(page, "firstCamera.hidden")
    check(s.setup_done("webcam"), f"{name}: dá para seguir só com a webcam")
    s.cfg = before
    page.evaluate("async () => { apply(await api('/settings')); render(await api('/registry')); await firstUse(); }")


def check_windows(page, name):
    """Janelas do painel: cancelar não apaga, editar mantém a senha, chave sai por botão, e tudo cabe na tela."""
    ids = lambda: [c.id for c in s.cfg.cameras]
    before = s.cfg
    go(page, "vision")
    page.click("#cameraNew")
    page.select_option("#cameraForm [name=brand]", "yoosee")
    for field, value in dict(host="192.168.0.88", name="Varanda", room="Fora", password="segredo").items():
        page.fill(f"#cameraForm [name={field}]", value)
    page.screenshot(path=str(out / f"{name}-janela-camera.png"))
    box = page.locator("#cameraBox").bounding_box()
    check(box["x"] >= 0 and box["y"] >= 0 and box["x"] + box["width"] <= page.viewport_size["width"] and box["y"] + box["height"] <= page.viewport_size["height"], f"{name}: janela inteira na tela")
    page.click("#cameraSave")
    wait(page, "!cameraBox.open && cameras.textContent.includes('Varanda')")
    card = "#cameras .card:has-text('Varanda')"
    page.click(f"{card} button:has-text('Editar')")
    check(page.input_value("#cameraForm [name=brand]") == "yoosee" and not page.input_value("#cameraForm [name=password]"), f"{name}: editar câmera traz a marca e não mostra a senha")
    page.fill("#cameraForm [name=room]", "Jardim")
    page.click("#cameraSave")
    wait(page, "!cameraBox.open && cameras.textContent.includes('Jardim')")
    saved = next(c for c in s.cfg.cameras if c.name == "Varanda")
    check((saved.room, saved.password, saved.path) == ("Jardim", "segredo", "/onvif2") and ids().count(saved.id) == 1, f"{name}: editar mantém a senha e não duplica")
    more(page, card, "Excluir", confirm=False)
    page.wait_for_selector("dialog.ask[open]")
    page.screenshot(path=str(out / f"{name}-janela-excluir.png"))
    check(page.evaluate("document.activeElement.textContent") == "Cancelar" and "Varanda" in page.inner_text("dialog.ask"), f"{name}: apagar diz o quê, e o foco começa em Cancelar")
    page.keyboard.press("Enter")
    wait(page, "!document.querySelector('dialog.ask')")
    check(saved.id in ids(), f"{name}: Enter distraído não apaga")
    more(page, card, "Excluir", confirm=False)
    page.keyboard.press("Escape")
    wait(page, "!document.querySelector('dialog.ask')")
    check(saved.id in ids(), f"{name}: Esc não apaga")
    page.click(f"{card} [data-icon=more]")
    page.screenshot(path=str(out / f"{name}-menu-acoes.png"))
    page.keyboard.press("Escape")
    check(page.evaluate("!document.querySelector('.menu:popover-open')"), f"{name}: Esc fecha o menu de ações")
    more(page, card, "Excluir")
    wait(page, "!cameras.textContent.includes('Varanda')")
    check(saved.id not in ids(), f"{name}: confirmar apaga a câmera")
    s.cfg = k.config(**{**before.model_dump(), "gemini": "g" * 30})
    page.evaluate("async () => apply(await api('/settings'))")
    go(page, "assistant")
    page.click("label:has([name=gemini]) .forget")
    sure(page)
    wait(page, "document.querySelector('label:has([name=gemini]) .forget').hidden")
    check(not s.cfg.gemini and s.cfg.password == before.password, f"{name}: a chave sai pelo botão, sem mexer no resto")
    page.fill("[name=persona]", "Fale pouco.")
    check(page.is_visible(".unsaved"), f"{name}: avisa que há alterações não salvas")
    page.screenshot(path=str(out / f"{name}-nao-salvo.png"))
    page.evaluate("async () => { try { await api('/cameras', {}); } catch (err) { notice(err); } }")
    check(page.evaluate("toast.classList.contains('bad') && toast.matches(':popover-open')"), f"{name}: erro aparece como erro")
    page.click("#toastClose")
    check(page.is_hidden("#toast"), f"{name}: o aviso pode ser fechado")
    if name == "celular":
        page.click("#menuGo")
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / f"{name}-menu.png"))
        page.keyboard.press("Escape")
        check(page.evaluate("menuGo.getAttribute('aria-expanded') === 'false'"), f"{name}: Esc fecha o menu")
    s.cfg = before
    page.evaluate("async () => { apply(await api('/settings')); render(await api('/registry')); }")


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream=device-count=2", "--use-fake-ui-for-media-stream", "--mute-audio",
                                                       f"--use-file-for-fake-audio-capture={mic}"])
    for name, size in (("desktop", (1280, 900)), ("celular", (390, 844))):
        if sys.argv[2:3] and name != sys.argv[2]:
            continue
        ctx = browser.new_context(viewport=dict(width=size[0], height=size[1]), permissions=["camera", "microphone"], locale="pt-BR")
        # Nada de som nos alto-falantes de quem está testando: a voz do sistema vira registro em `said`.
        ctx.add_init_script("""window.said = [];
          speechSynthesis.getVoices = () => [["Microsoft Daniel", "pt-BR", true], ["Google português do Brasil", "pt-BR", false], ["Microsoft Maria", "pt-BR", true], ["Microsoft Zira", "en-US", true]]
            .map(([name, lang, localService]) => ({name, lang, localService}));
          Object.defineProperty(SpeechSynthesisUtterance.prototype, "voice", {get() { return this.chosen; }, set(v) { this.chosen = v; }});
          speechSynthesis.speak = (x) => { said.push([x.text, x.voice?.name]); setTimeout(() => x.onend?.(), 50); };""")
        page, errors = ctx.new_page(), []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and errors.append(m.text))
        page.on("dialog", lambda d: (errors.append("janela do navegador: " + d.message), d.dismiss()))
        net.missing = ("gemma3:4b",) if name == "desktop" else ()
        if name == "desktop":  # como o INICIAR abre
            page.goto(f"http://127.0.0.1:{PORT}/#token={s.ADMIN}")
        else:
            page.goto(f"http://127.0.0.1:{PORT}/")
            page.fill("#token", "errado")
            page.click("#auth button")
            wait(page, "!loginError.hidden && loginError.textContent.includes('Token incorreto')")
            check(page.is_visible("#login") and not page.evaluate("sessionStorage.length"), "token errado explica e não fica guardado")
            page.check("#tokenShow")
            check(page.get_attribute("#token", "type") == "text", "dá para conferir o token digitado")
            box = page.locator("#auth button").bounding_box()
            check(box["height"] < 60 and box["width"] > 200, f"botão de entrar inteiro, em uma linha ({box['width']:.0f}x{box['height']:.0f})")
            page.fill("#token", "ADMIN_TOKEN=" + s.ADMIN)
            page.click("#auth button")
        page.wait_for_selector("#desk:not([hidden])")
        check(s.ADMIN not in page.url, f"{name}: token fora do endereço")
        wait(page, "document.querySelector('#startSteps').children.length === 4")
        check(page.evaluate("document.querySelector('nav').scrollWidth <= document.querySelector('nav').clientWidth"),
              f"{name}: menu sem rolagem lateral")
        if "janelas" in PARTS:
            check_windows(page, name)
        if PARTS == ["janelas"]:
            check(not (errors := [e for e in errors if "403" not in e and "422" not in e]), f"{name}: sem erro no console {errors[:3]}")
            ctx.close()
            continue
        if name == "desktop":
            page.wait_for_selector("#firstUse:not([hidden])")
            check(page.locator("#firstModel option").all_inner_texts() == ["qwen3.5:4b"], "primeiro uso oferece só modelo com visão")
            page.click("#firstSave")
            page.wait_for_selector("#firstUse", state="hidden")
            check(s.cfg.local == "qwen3.5:4b" and s.cfg.host == "192.168.0.9" and s.cfg.password == "p" and s.cfg.allow_voice,
                  "escolher o modelo mantém o resto da configuração")
        else:
            check(page.is_hidden("#firstUse"), "aviso de modelo não aparece quando está instalado")
        check(page.locator("#sources button").all_inner_texts()[-1] == "Webcam" and page.locator("#sources [data-camera]").count() == len(s.cfg.cameras) + 1, f"{name}: uma aba para cada câmera")
        page.click("#sources [data-camera=principal]")
        wait(page, "hint.textContent.includes('não responde na rede') && idle.offsetHeight > 0")
        check(page.inner_text("#ready") == "Sem imagem" and not page.query_selector("#alarm"), f"{name}: aba de câmera fora do ar diz o motivo no lugar da imagem")
        page.click("#sources [data-camera=esc]")
        page.wait_for_selector("#still:not([hidden])")
        check(page.evaluate("live.id === 'esc' && document.querySelector('#sources .on').dataset.camera === 'esc'"), f"{name}: clicar na aba já mostra a câmera ao vivo")
        page.click("#stop")
        check(page.is_visible("#wall") and not page.query_selector(".tile"), f"{name}: câmeras da casa só ligam por clique")
        page.click("#wallGo")
        wait(page, "document.querySelector('.tile[data-camera=esc] img').naturalWidth > 0 && document.querySelector('.tile[data-camera=principal]').textContent.includes('não responde na rede')")
        page.evaluate("window.wallBefore = document.querySelector('.tile[data-camera=esc] img').src")
        wait(page, "document.querySelector('.tile[data-camera=esc] img').src !== wallBefore")
        page.click(".tile[data-camera=esc]")
        check(page.evaluate("document.querySelector('.tile[data-camera=esc]').offsetWidth >= document.querySelector('#wallGrid').offsetWidth - 2 && document.documentElement.scrollWidth <= document.documentElement.clientWidth"), f"{name}: todas as câmeras ao vivo; clicar amplia")
        page.locator("#wall").screenshot(path=str(out / f"{name}-cameras.png"))
        page.click(".tile[data-camera=esc]")
        go(page, "routines")
        check(not page.query_selector(".tile"), f"{name}: sair da Central para as imagens das câmeras")
        go(page, "desk")
        page.wait_for_selector(".tile")
        page.click("#wallGo")
        page.click("#capture")
        page.wait_for_selector("#still:not([hidden])")
        check("simulada" in page.inner_text("#when"), f"{name}: origem simulada visível")
        check(page.inner_text("#when").startswith("Ao vivo") and page.is_hidden("#devices"), f"{name}: câmera de rede ativa ao vivo, como a webcam")
        page.evaluate("window.before = still.src")
        wait(page, "still.src !== before")
        page.screenshot(path=str(out / f"{name}-simulada.png"), full_page=True)
        go(page, "routines")
        check(page.evaluate("live === null && still.hidden"), f"{name}: sair da Central solta a câmera de rede")
        go(page, "desk")
        page.click("#capture")
        page.wait_for_selector("#still:not([hidden])")
        page.click("#capture")
        wait(page, "live === null && picture && pictureOf === 'esc' && document.querySelector('#mode').value === 'image'")
        check(page.is_visible("#still"), f"{name}: capturar congela o quadro da câmera de rede")
        page.click("#sources [data-camera=coz]")
        wait(page, "live?.id === 'coz' && live.image")
        page.click("#stop")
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
        go(page, "assistant")
        page.fill("[name=gemini]", "k")
        for field in ("text", "vision", "speech"):
            page.select_option(f"[name={field}]", "gemini")
        page.check("[name=allow_cloud]")
        page.uncheck("[name=strict_local]")
        page.locator("[data-view=assistant] .save button").click()
        wait(page, "document.querySelector('#toast').innerText.includes('salva')")
        go(page, "desk")
        net.gemini = gemini
        spoken.clear(), asked.clear()
        page.click("#talkGo")
        wait(page, "document.querySelector('#talkState').textContent.includes('Ouvindo')")
        page.evaluate("soundBox.open = true")
        check(page.is_visible("#mics"), f"{name}: escolha de microfone visível")
        page.evaluate("window.voz = mic.getAudioTracks()[0]")
        wait(page, "document.querySelector('#feed').innerText.includes('Vejo uma caixa.') && document.querySelector('#feed').innerText.includes('O que você vê?')", 40)
        wait(page, "document.querySelector('#talkState').textContent.includes('encerrada')", 40)
        check(asked == [[None, "image/jpeg"]] and "Até logo!" in spoken and "Vejo uma caixa." in spoken,
              f"{name}: conversa ouve, vê, responde e encerra por voz")
        check(page.evaluate("voz.readyState") == "ended", f"{name}: microfone desligado ao encerrar")
        check_talk_over(page, name)
        page.click("#sources [data-camera=esc]")
        wait(page, "live?.id === 'esc' && live.image")
        asked.clear()
        dictation[:] = ["Encerrar conversa.", "O que você está vendo?"]
        page.click("#talkGo")
        wait(page, "live?.id === 'esc' && !stream && document.querySelector('#talkState').textContent.includes('Ouvindo')", 20)
        wait(page, "document.querySelector('#talkState').textContent.includes('encerrada')", 40)
        check(asked == [[None, "image/jpeg"]] and page.evaluate("!stream && live?.id === 'esc'"), f"{name}: a conversa vê pela câmera de rede escolhida, sem ligar a webcam")
        page.click("#stop")
        page.click("#usb")
        asked.clear(), spoken.clear()
        names = [c.name for c in s.cfg.cameras]
        dictation[:] = ["Encerrar conversa.", "Olha na " + " e no ".join(names)]
        page.click("#talkGo")
        wait(page, "document.querySelector('#talkState').textContent.includes('Ouvindo')", 20)
        wait(page, "document.querySelector('#talkState').textContent.includes('encerrada')", 40)
        check("rodapé mostra a versão do servidor", page.inner_text("#version") == f"DomusMind Studio · {s.VERSION}")
        check(any("avaliando as câmeras" in x for x in spoken) and "Vejo uma caixa." in spoken and page.locator("#feed .shots figure").count() >= 2,
              f"{name}: avisa que vai demorar, olha as câmeras citadas e mostra o que viu {spoken}")
        page.click("#stop")
        s.cfg = before
        page.evaluate("async () => apply(await api('/settings'))")
        for view in ("desk", "terminals", "assistant", "vision", "routines", "memory", "automation", "diagnostics", "help"):
            go(page, f"{view}")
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
        check_first_use(page, name)
        if name == "desktop":
            go(page, "terminals")
            page.click("#pending button")
            page.fill("#terminalForm [name=name]", "Quarto")
            page.click("#terminalSave")
            wait(page, "document.querySelector('#terminals').innerText.includes('Quarto')")
            check(any(t.origin == "9" * 32 for t in s.cfg.terminals), "cadastro a partir do aparelho pendente")
            go(page, "assistant")
            page.check("[name=strict_local]")
            page.locator("[data-view=assistant] .save button").click()
            wait(page, "document.querySelector('#toast').innerText.includes('salva')")
            check(s.cfg.strict_local and len(s.cfg.terminals) == 3 and s.cfg.password == "p", "salvar mantém cadastros e senha")
        for language, word in () if "telas" not in PARTS else (("en-US", "Automation"), ("es-ES", "Automatización"), ("pt-BR", "Automação")):
            page.select_option("#lang", language)
            wait(page, f"document.querySelector('[data-go=automation]').textContent === '{word}'")
            for _ in range(50):
                if s.cfg.language == language:
                    break
                page.wait_for_timeout(100)
            check(s.cfg.language == language, f"{name}: {language} vale também para a resposta")
            left = []
            for view in ("desk", "terminals", "assistant", "vision", "routines", "memory", "automation", "diagnostics", "help"):
                go(page, f"{view}")
                if view == "diagnostics":
                    page.click("#diagRun")
                    page.wait_for_timeout(300)
                if language != "pt-BR" and view in ("vision", "terminals"):
                    for opener in ("#cameraNew", "#cameras .card button") if view == "vision" else ("#terminalNew",):
                        page.locator(opener).first.click()
                        left += page.evaluate(LEFTOVER)
                        page.keyboard.press("Escape")
                page.wait_for_timeout(150)
                if language != "pt-BR":
                    left += page.evaluate(LEFTOVER)
                wide = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                if wide > 0:
                    left.append(f"{view}: rolagem {wide}px")
                page.screenshot(path=str(out / f"{name}-{view}-{language}.png"), full_page=True)
            check(not left, f"{name}: {language} sem texto em português nem rolagem {sorted(set(left))[:12]}")
        if "rotinas" in PARTS:
            check_routines(page, name)
            check_memory(page, name)
        if "pessoas" in PARTS:
            check_faces(page, name)
            check_meet(page, name, dictation)
            check_local(page, name)
            check_output(page, name)
            check_voices(page, name, dictation)
        errors = [e for e in errors if not any(code in e for code in ("403", "422", "502"))]  # o navegador registra a recusa do token errado e a câmera de teste que não existe
        check(not errors, f"{name}: sem erro no console {errors[:3]}")
        if page.is_visible("#menuGo"):
            page.click("#menuGo")
            page.wait_for_timeout(250)
        page.click("#exit")
        page.wait_for_selector("#login:not([hidden])")
        page.reload()
        check(page.is_visible("#login") and not page.evaluate("sessionStorage.length"), f"{name}: sair apaga o acesso desta aba")
        ctx.close()
    browser.close()
print("FALHOU" if failed else "tudo certo")
sys.exit(bool(failed))
