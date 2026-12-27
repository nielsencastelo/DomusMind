"""Para qual câmera olhar, com o Gemini de verdade: python tests/bench/eyes_real.py [repetições]. Precisa de GEMINI_API_KEY. Só vai texto."""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
from testkit import config, reset, s

CAMERAS = {"quintal": "Quintal", "sala": "Sala Interna", "hik": "Hikvision Escritório"}
CASES = [
    ("o que está acontecendo no quintal", "quintal"), ("olha pra quinta pra mim", "quintal"), ("olhe pra sala", "sala"), ("dá uma olhada no escritório", "hik"), ("vê na rick vision se tem alguém", "hik"),
    ("como está lá fora?", "quintal"), ("o cachorro está na área de fora?", "quintal"), ("cadê meu avô?", "all"), ("procura o gato pra mim", "all"), ("tem alguém em casa?", "all"),
    ("está tudo bem por aí?", "all"), ("onde eu deixei minha mochila?", "all"), ("vê se as crianças estão dormindo", "all"), ("acha a minha filha", "all"), ("olha a sala e o quintal", "quintal sala"),
    ("o que você está vendo?", "here"), ("o que eu estou segurando?", "here"), ("você acha que vai chover amanhã?", "none"), ("me mostra uma receita de bolo", "none"), ("quem é o presidente do Brasil?", "none"),
    ("onde fica a Islândia?", "none"), ("procura na internet o preço do dólar", "none"), ("acha que eu devo viajar?", "none"), ("where is my dog?", "all"), ("mira el patio", "quintal"),
]


async def one(text, want):
    q = s.Question(question=text, chat=True, session=f"e{abs(hash((text, want, os.urandom(4))))}", image="x" * 200)
    found, everywhere = await s.where_to_look(q)
    got = "all" if everywhere else " ".join(sorted(found)) or "none"
    ok = got == want or (want in ("here", "none") and got == "none")
    return ok, f"{'ok ' if ok else 'ERR'} {text} -> {got}" + ("" if ok else f" (esperado {want})")


async def main():
    reset(config(text="gemini", vision="gemini", allow_cloud=True, gemini=os.environ["GEMINI_API_KEY"],
                 cameras=[dict(id=i, name=n.split()[0] if i == "hik" else n, room="Escritório" if i == "hik" else "", kind="synthetic") for i, n in CAMERAS.items()]))
    gate = asyncio.Semaphore(10)

    async def run(case):
        async with gate:
            return await one(*case)

    out = await asyncio.gather(*(run(c) for c in CASES * int((sys.argv[1:] or [1])[0])))
    print("\n".join(sorted({t for ok, t in out if not ok}) or ["tudo certo"]))
    print(f"câmera certa: {sum(ok for ok, _ in out)} de {len(out)}")


asyncio.run(main())
