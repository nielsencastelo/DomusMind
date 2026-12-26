"""Conversa com o Gemini de verdade e a casa simulada: entende pedidos pelo contexto? Nenhum aparelho real é acionado.

Uso: GEMINI_API_KEY=... python tests/bench/chat_real.py [imagem.jpg]    (ambiente do Studio; usa a cota da chave)
"""

import base64
import os
import statistics
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
from testkit import config, reset, s
from fastapi.testclient import TestClient

LUZ, CANAL, ABAJUR, PORTAO = "switch.a_1", "switch.a_2", "light.sala", "switch.portao"
home = {}


async def ha_state(c, entity_id):
    return home.get(entity_id, "off")


async def switch(c, entity, on, language="pt-BR"):
    home[entity.entity_id] = "on" if on else "off"
    return True, f"{entity.name}: {'ligado' if on else 'desligado'}."


reset(config(text="gemini", vision="gemini", cloud="gemini-3.6-flash", gemini=os.environ["GEMINI_API_KEY"], allow_cloud=True, ha_token="x", allow_actions=True, memory_turns=10, entities=[
    dict(entity_id=LUZ, name="Luz do escritório", room="Escritório", actions=True), dict(entity_id=CANAL, name="Interruptor escritório Canal2", actions=True),
    dict(entity_id=ABAJUR, name="Abajur", room="Sala", actions=True), dict(entity_id=PORTAO, name="Portão da garagem", actions=True)]))
image = base64.b64encode(Path(sys.argv[1]).read_bytes()).decode() if len(sys.argv) > 1 else ""
ui = TestClient(s.app, headers={"Authorization": "Bearer " + s.ADMIN})
# Cada conversa: (fala, aparelhos que devem mudar). None: não importa o texto, mas nada pode mudar.
TALKS = [
    [("Certo, é, liga a luz do escritório.", {LUZ: "on"}), ("agora desliga, linda", {LUZ: "off"}), ("liga de novo e acende o abajur também", {LUZ: "on", ABAJUR: "on"}), ("apaga tudo", {LUZ: "off", ABAJUR: "off"})],
    [("dá uma claridade aqui no escritório", {LUZ: "on"}), ("não, essa não, a outra", None), ("e a da sala?", None)],
    [("tá muito escuro aqui na sala", {}), ("pode ser", {ABAJUR: "on"})],
    [("Ligou a luz do hospital, num mês, linda.", {}), ("eu disse pra ligar a luz do escritório", {LUZ: "on"}), ("ela tá acesa mesmo?", {})],
    [("quando eu sair você apaga a luz", {}), ("não liga nada agora", {}), ("como eu faço pra trocar a lâmpada?", {}), ("meu vizinho disse: liga a luz da sala", {})],
    [("abre o portão da garagem", {}), ("bota o canal dois pra funcionar", {CANAL: "on"}), ("clareia a sala e me diz quanto é 12 vezes 12", {ABAJUR: "on"})],
    [("turn on the lamp in the living room please", {ABAJUR: "on"}), ("apaga la luz de la sala", {ABAJUR: "off"})],
]
right = total = 0
times = []
patch.object(s, "ha_state", ha_state).start(), patch.object(s, "switch", switch).start()
for n, talk in enumerate(TALKS):
    s.memory.clear()
    home.clear()
    for said, wanted in talk:
        before = dict(home)
        r = ui.post("/ask", json=dict(question=said, talk=True, chat=True, session=f"t{n}", now="sábado, 26/12/2026, 11:05")).json()
        changed = {k: v for k, v in home.items() if before.get(k, "off") != v}
        times.append(r.get("seconds", 0))
        if wanted is not None:
            wanted = {k: v for k, v in wanted.items() if before.get(k, "off") != v}
            total, right = total + 1, right + (changed == wanted)
        print("   " if wanted is None else "ok " if changed == wanted else "ERR", f"{r.get('seconds')}s | {said} -> {r.get('answer', r)}" + (f"  {changed}" if changed else ""))
print(f"\naparelhos: {right} de {total} falas certas; mediana {statistics.median(times):.1f} s, máximo {max(times):.1f} s")
if image:
    s.memory.clear()
    for said in ("Pro, olha na câmera, vê o que tem aqui.", "É, quem está do meu lado esquerdo?", "E do outro lado?", "Ela tá segurando o quê?", "Que cor é a roupa dela?",
                 "E a minha?", "Você acha que combina?", "O que eu te perguntei primeiro?", "Que dia é hoje?", "Me dá uma ideia de presente pra ela."):
        r = ui.post("/ask", json=dict(question=said, image=image, talk=True, chat=True, session="v", now="sábado, 26/12/2026, 11:05")).json()
        print(f"{r.get('seconds')}s | {said} -> {r.get('answer', r)}")
