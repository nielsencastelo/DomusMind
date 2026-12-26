"""Rotinas pedidas ao Gemini de verdade, com casa e câmeras simuladas. Nada real é acionado.

Uso: GEMINI_API_KEY=... python tests/bench/routines_real.py [repetições] [conversas]    (ambiente do Studio; usa a cota da chave)
"""

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
# Cada conversa começa sem rotinas. O último item diz o que deve existir no fim.
TALKS = {
    "alguém sai": (["Fica de olho na câmera e, se alguém sair, me chama.", "sim"],
                   lambda r: len(r) == 1 and r[0].trigger.event == "leaves" and r[0].actions[0].type == "alert"),
    "idoso, sem rosto cadastrado": (["fica de olho na câmera, se um idoso ou meu pai sair faça um alerta pra mim ou me chame", "qualquer pessoa", "pode"],
                                    lambda r: len(r) == 1 and r[0].trigger.event == "leaves" and not r[0].trigger.who and not r[0].trigger.label),
    "aparece na cozinha à noite": (["me avisa se aparecer alguém na cozinha entre dez da noite e seis da manhã", "sim"],
                                   lambda r: len(r) == 1 and r[0].trigger.event == "appears" and r[0].trigger.cameras == ["coz"] and (r[0].start, r[0].end) == ("22:00", "06:00")),
    "horário e edição": (["apaga a luz do escritório todo dia às dez da noite", "muda essa rotina para onze e meia"],
                         lambda r: len(r) == 1 and r[0].trigger.at == "23:30" and r[0].actions[0].entity_id == "light.a" and not r[0].actions[0].on),
    "lembrete": (["me lembra de tomar o remédio amanhã às oito da manhã"], lambda r: len(r) == 1 and r[0].trigger.at == "08:00" and r[0].trigger.date),
    "dias úteis, hora por extenso": (["liga a luz do escritório de segunda a sexta às sete da manhã"], lambda r: len(r) == 1 and r[0].trigger.at == "07:00" and r[0].trigger.days == [0, 1, 2, 3, 4]),
    "apagar": (["liga a luz do escritório de segunda a sexta às sete", "apaga essa rotina", "sim"], lambda r: not r),
    "desiste": (["fica de olho na sala e me chama se alguém sair", "não, deixa pra lá"], lambda r: not r),
    "não é rotina": (["o que é uma rotina saudável para um idoso?", "liga a luz do escritório"], lambda r: not r),
    "english": (["keep an eye on the camera and call me if someone leaves", "yes"], lambda r: len(r) == 1 and r[0].trigger.event == "leaves"),
}


def talk(name):
    from fastapi.testclient import TestClient
    from testkit import config, reset, s

    async def switch(c, entity, on, language="pt-BR"):
        return True, "ok"

    class Looker:
        def available(self):
            return True

        def find(self, frame):
            return []

    s.switch, s.looker = switch, Looker()
    reset(config(text="gemini", vision="gemini", cloud="gemini-3.6-flash", gemini=os.environ["GEMINI_API_KEY"], allow_cloud=True, ha_token="x", allow_actions=True,
                 entities=[dict(entity_id="light.a", name="Luz do escritório", room="Escritório", actions=True)],
                 cameras=[dict(id="sala", name="Sala", kind="synthetic"), dict(id="coz", name="Cozinha", kind="synthetic")]))
    s.plans = s.routines.Book(s.DATA / f"real-{os.getpid()}-{time.time_ns()}.bin", s.vault)
    ui, lines = TestClient(s.app, headers={"Authorization": "Bearer " + s.ADMIN}), []
    for said in TALKS[name][0]:
        r = ui.post("/ask", json=dict(question=said, talk=True, chat=True, session="r", now="sábado, 26/12/2026, 11:05")).json()
        lines.append(f"   {r.get('seconds')}s | {said} -> {r.get('answer', r)}")
    saved = s.plans.data.routines
    ok = bool(TALKS[name][1](saved))
    return ok, "\n".join([("ok  " if ok else "ERR ") + name, *lines, *(f"   = {r.trigger.model_dump()} {r.start}-{r.end} {[a.model_dump() for a in r.actions]}" for r in saved if not ok)])


if __name__ == "__main__":
    chosen = [n for n in TALKS if not sys.argv[2:] or n in sys.argv[2:]] * int((sys.argv[1:] or [1])[0])
    with ProcessPoolExecutor(3) as pool:
        results = list(pool.map(talk, chosen))
    print("\n".join(text for _, text in results))
    print(f"\nrotinas: {sum(ok for ok, _ in results)} de {len(results)} conversas certas")
