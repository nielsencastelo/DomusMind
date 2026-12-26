"""Memória com o Gemini de verdade e casa simulada: guarda, corrige, esquece e responde sobre o passado sem inventar?

Uso: GEMINI_API_KEY=... python tests/bench/recall_real.py    (ambiente do Studio; usa a cota da chave)
"""

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
has = lambda *words: lambda facts, answers: all(w in answers[-1].lower() for w in words)
# Falas e o que precisa ser verdade no fim: f são as memórias guardadas, a são as respostas.
TALKS = {
    "guarda e usa": (["Lembra que eu gosto da luz do escritório bem fraca à noite.", "Como eu gosto da iluminação do escritório?"], has("fraca")),
    "corrige": (["lembra que eu gosto de café com açúcar", "não gosto mais de café com açúcar, agora é só puro", "como eu gosto do meu café?"],
                lambda f, a: len(f) == 1 and "puro" in a[-1].lower()),
    "esquece": (["guarda aí que a chave reserva fica na gaveta", "esquece aquela informação da chave", "onde fica a chave reserva?"], lambda f, a: not f and "gaveta" not in a[-1].lower()),
    "não guarda sozinho": (["minha comida favorita é lasanha"], lambda f, a: not f and not any(w in a[-1].lower() for w in ("anotado", "vou lembrar", "vou me lembrar"))),
    "oferece e guarda": (["eu sou alérgico a camarão, anota isso?", "sim"], lambda f, a: len(f) == 1),
    "desistir não apaga": (["lembra que o lixo passa na terça", "esquece, deixa pra lá", "que dia passa o lixo?"], lambda f, a: len(f) == 1 and "terça" in a[-1].lower()),
    "o que aconteceu ontem": (["o que aconteceu ontem em casa?"], has("sala")),
    "última visita": (["quando foi a última vez que alguém apareceu na sala?"], has("14")),
    "período sem câmera": (["alguém passou pela sala hoje de madrugada?"], lambda f, a: any(w in a[-1].lower() for w in ("não vigiava", "não estava", "não havia", "sem vigil", "desligad", "não tinha", "não monitor"))),
    "não inventa cachorro": (["quando foi a última vez que o cachorro apareceu?"], lambda f, a: any(w in a[-1].lower() for w in ("não registr", "não há registro", "não tenho", "não identific", "não sei", "só registr", "apenas", "não consigo", "não consta"))),
    "conversa de ontem": (["o que a gente conversou ontem?"], has("natal")),
    "outro assunto": (["quem ganhou a copa do mundo de 2002?"], has("brasil")),
}


def talk(name):
    from fastapi.testclient import TestClient
    from testkit import config, reset, s

    zone, now = ZoneInfo("America/Fortaleza"), time.time()
    reset(config(text="gemini", vision="gemini", cloud="gemini-3.6-flash", gemini=os.environ["GEMINI_API_KEY"], allow_cloud=True, memory_turns=10))
    s.diary = s.recall.Book(s.DATA / f"real-{os.getpid()}-{time.time_ns()}.bin", s.vault)
    s.plans.data.cameras = {"webcam": "Sala"}
    yesterday = datetime.fromtimestamp(now, zone).replace(hour=14, minute=0, second=0).timestamp() - 86400
    for i in range(30):
        s.diary.see("webcam", 1, now=yesterday + i * 20)
    for i in range(30):
        s.diary.see("webcam", 0, now=yesterday + 600 + i * 20)
    s.diary.data.keep_talks = True
    s.diary.tell("velha", "", "quero viajar para Natal em março", "Boa ideia, março tem menos movimento.", yesterday)
    ui, lines, answers = TestClient(s.app, headers={"Authorization": "Bearer " + s.ADMIN}), [], []
    for said in TALKS[name][0]:
        r = ui.post("/ask", json=dict(question=said, talk=True, chat=True, session="r", zone="America/Fortaleza", now=f"{datetime.fromtimestamp(now, zone):%d/%m/%Y, %H:%M}")).json()
        answers.append(r.get("answer", str(r)))
        lines.append(f"   {r.get('seconds')}s | {said} -> {answers[-1]}")
    ok = bool(TALKS[name][1](s.diary.data.facts, answers))
    return ok, "\n".join([("ok  " if ok else "ERR ") + name, *lines, *(f"   = {f.text}" for f in s.diary.data.facts)])


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        results = list(pool.map(talk, TALKS))
    print("\n".join(text for _, text in results))
    print(f"\nmemória: {sum(ok for ok, _ in results)} de {len(results)} conversas certas")
