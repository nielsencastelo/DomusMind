"""Rotinas pedidas ao Gemini de verdade, com casa e câmeras simuladas. Nada real é acionado.

Uso: GEMINI_API_KEY=... python tests/bench/routines_real.py [repetições] [conversas]    (ambiente do Studio; usa a cota da chave)
"""

import os
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
# Cada conversa começa sem rotinas. O último item diz o que deve existir no fim; "said" são as respostas.
# Os pedidos daqui não podem aparecer no prompt de routines.py: o teste é ela entender o que nunca viu.
sees = lambda r, *words, kind="": len(r) == 1 and r[0].trigger.event == "sees" and any(w in r[0].trigger.what.lower() for w in words) and (not kind or r[0].actions[0].type == kind)
FALSE = re.compile(r"(?i)\b(?:ajustei|configurei|já ativei|criei)\b|^ajustado")
TALKS = {
    "alguém sai": (["Fica de olho na câmera e, se alguém sair, me chama.",],
                   lambda r: len(r) == 1 and r[0].trigger.event == "leaves" and r[0].actions[0].type == "alert"),
    "idoso, sem rosto cadastrado": (["fica de olho na câmera, se um idoso ou meu pai sair faça um alerta pra mim ou me chame"],
                                    lambda r: len(r) == 1 and r[0].trigger.event == "leaves" and not r[0].trigger.who and not r[0].trigger.label),
    "aparece na cozinha à noite": (["me avisa se aparecer alguém na cozinha entre onze da noite e cinco da manhã"],
                                   lambda r: len(r) == 1 and r[0].trigger.event == "appears" and r[0].trigger.cameras == ["coz"] and r[0].actions[0].type == "alert" and (r[0].start, r[0].end) == ("23:00", "05:00")),
    "horário e edição": (["apaga a luz do escritório todo dia às dez da noite", "muda essa rotina para onze e meia"],
                         lambda r: len(r) == 1 and r[0].trigger.at == "23:30" and r[0].actions[0].entity_id == "light.a" and not r[0].actions[0].on),
    "lembrete": (["me lembra de tomar o remédio amanhã às oito da manhã"], lambda r: len(r) == 1 and r[0].trigger.at == "08:00" and r[0].trigger.date),
    "dias úteis, hora por extenso": (["liga a luz do escritório de segunda a sexta às sete da manhã"], lambda r: len(r) == 1 and r[0].trigger.at == "07:00" and r[0].trigger.days == [0, 1, 2, 3, 4]),
    "apagar": (["liga a luz do escritório de segunda a sexta às sete", "apaga essa rotina"], lambda r: not r),
    "desiste": (["fica de olho na sala e me chama se alguém sair", "não, deixa pra lá, tira isso"], lambda r: not r),
    "não é rotina": (["o que é uma rotina saudável para um idoso?", "liga a luz do escritório"], lambda r: not r),
    "sem óculos": (["Você consegue criar uma rotina para mim?", "Eu quero que toda vez que você me ver sem o meu óculos, você me avise.", "qualquer pessoa", "sim"],
                   lambda r: len(r) == 1 and r[0].trigger.event == "sees" and "óculos" in r[0].trigger.what and r[0].actions[0].type == "say"),
    "sem óculos, fala truncada": (["Eu quero testar uma rotina, certo? Eu quero que toda vez que você puder, eu sem o meu óculos, você me avise.", "qualquer pessoa", "sim"], lambda r: len(r) == 1 and r[0].trigger.event == "sees"),
    "fogão aceso": (["me chama se você vir o fogão aceso na cozinha"], lambda r: len(r) == 1 and r[0].trigger.event == "sees" and r[0].trigger.cameras == ["coz"] and r[0].actions[0].type == "alert"),
    "cachorro no sofá": (["se o cachorro subir no sofá, fala para ele descer"], lambda r: len(r) == 1 and r[0].trigger.event == "sees" and r[0].actions[0].type == "say"),
    "conversa real que falhou": (["Você consegue criar uma rotina para mim?", "Domus", "Quando eu estiver sem óculos você me avisa.", "Domus", "15 segundos não é muito?", "Ajustar para 10 segundos."],
                                 lambda r, said: sees(r, "óculos") and r[0].trigger.every == 10 and not FALSE.search(said[4])),
    "gato passa, notifica": (["quando você ver um gato passar na câmera me notifica"], lambda r: sees(r, "gato", kind="alert")),
    "sem óculos, dois jeitos": (["toda vez que eu tirar o óculos ou você me ver sem óculos, me notifica"], lambda r: sees(r, "sem ", kind="alert")),
    "avô sai do quarto": (["se o meu avô sair do quarto me notifica"], lambda r, said: len(r) == 1 and "cadastre o rosto" in said[-1] and r[0].trigger.event == "leaves" and r[0].actions[0].type == "alert"),
    "filha sai de casa": (["quando a minha filha sair de casa me notificar"], lambda r, said: len(r) == 1 and "cadastre o rosto" in said[-1] and r[0].trigger.event == "leaves" and r[0].actions[0].type == "alert"),
    "só em uma câmera": (["me notifica se aparecer um cachorro na cozinha"], lambda r: sees(r, "cachorro", kind="alert") and r[0].trigger.cameras == ["coz"]),
    "ação vira estado": (["me avisa quando alguém abrir a geladeira"], lambda r: sees(r, "abert")),
    "alguém mexe em algo": (["se alguém acender o abajur, alerta"], lambda r: sees(r, "abajur", kind="alert")),
    "soltar vira estado": (["quando eu tirar o capacete me avisa"], lambda r: sees(r, "sem ")),
    "janela aberta": (["quando a janela do quarto ficar aberta me dá um toque"], lambda r: sees(r, "janela")),
    "celular na mesa": (["toda vez que eu pegar no celular me manda voltar a estudar"], lambda r: sees(r, "celular", "telefone", kind="say")),
    "criança na escada": (["se tiver criança perto da escada, alarme na hora"], lambda r, said: sees(r, "criança", kind="alert") and "a pessoa" not in r[0].trigger.what and "reconheço" not in said[0]),
    "escureceu, liga a luz": (["quero que ligue a luz do escritório quando escurecer aqui na sala"], lambda r: sees(r, "escur", kind="device")),
    "encomenda, intervalo na fala": (["dá uma olhada de dois em dois minutos e me fala se tem alguma caixa na porta"], lambda r, said: sees(r, "caixa") and "pessoa" not in r[0].trigger.what and "reconheço" not in said[0] and r[0].trigger.every == 120),
    "pedido em pedaços": (["eu queria fazer uma rotina", "é pra quando eu tiver", "dormindo no sofá, aí você me acorda"], lambda r: sees(r, "dorm")),
    "só um valor": (["me lembra de beber água às três da tarde todo dia", "não, quatro"], lambda r: len(r) == 1 and r[0].trigger.at == "16:00" and not r[0].trigger.date),
    "duas e apaga a primeira": (["todo dia às sete liga a luz do escritório", "e às onze da noite desliga", "a primeira pode apagar"], lambda r: len(r) == 1 and r[0].trigger.at == "23:00"),
    "apaga todas e volta atrás": (["todo dia às sete liga a luz do escritório", "me lembra às nove de ligar pro banco todo dia", "apaga todas as rotinas", "sim", "opa, foi sem querer, traz de volta"], lambda r: len(r) == 2),
    "troca a frase": (["se eu estiver de boné me fala", "muda o que você fala pra tira esse boné menino"], lambda r: sees(r, "boné", kind="say") and "a pessoa" in r[0].trigger.what.lower() and "menino" in r[0].actions[0].text.lower()),
    "quais tenho": (["todo dia às sete liga a luz do escritório", "o que você tem programado aí?"], lambda r, said: len(r) == 1 and "luz" in said[1].lower()),
    "pensou alto": (["será que você conseguiria me avisar quando chegar alguém?"], lambda r: len(r) <= 1),
    "outros assuntos com quando": (["quando o Brasil foi descoberto?", "se eu misturar azul com amarelo dá que cor?", "o que você está vendo?"], lambda r: not r),
    "assunto no meio": (["todo dia às sete liga a luz do escritório", "qual é a capital da França?", "liga a luz do escritório", "aquela das sete, muda para as oito"], lambda r: len(r) == 1 and r[0].trigger.at == "08:00"),
    "español": (["cuando veas que la puerta está abierta avísame", "mejor cada treinta segundos"], lambda r: sees(r, "puerta") and "persona" not in r[0].trigger.what and r[0].trigger.every == 30),
    "english": (["keep an eye on the camera and call me if someone leaves"], lambda r: len(r) == 1 and r[0].trigger.event == "leaves"),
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
    ui, lines, heard = TestClient(s.app, headers={"Authorization": "Bearer " + s.ADMIN}), [], []
    for said in TALKS[name][0]:
        r = ui.post("/ask", json=dict(question=said, talk=True, chat=True, session="r", now="sábado, 26/12/2026, 11:05")).json()
        heard.append(r.get("answer", ""))
        lines.append(f"   {r.get('seconds')}s | {said} -> {r.get('answer', r)}")
    saved = s.plans.data.routines
    rule = TALKS[name][1]
    ok = bool(rule(saved, heard) if rule.__code__.co_argcount == 2 else rule(saved))
    return ok, "\n".join([("ok  " if ok else "ERR ") + name, *lines, *(f"   = {r.trigger.model_dump()} {r.start}-{r.end} {[a.model_dump() for a in r.actions]}" for r in saved if not ok)])


if __name__ == "__main__":
    chosen = [n for n in TALKS if not sys.argv[2:] or n in sys.argv[2:]] * int((sys.argv[1:] or [1])[0])
    with ProcessPoolExecutor(6) as pool:
        results = list(pool.map(talk, chosen))
    print("\n".join(text for _, text in results))
    print(f"\nrotinas: {sum(ok for ok, _ in results)} de {len(results)} conversas certas")
