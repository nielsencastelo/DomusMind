"""Leva as perguntas da skill, guardadas no site, até a ponte local, e devolve a resposta.

Só abre conexões de saída: nenhuma porta de casa fica exposta. Trafega texto, nunca imagem.
"""

import asyncio
import logging
import os
import time
from urllib.parse import urlsplit

import httpx

log = logging.getLogger("relay")
SPEECH = {403: "O Domus não autorizou este pedido. Confira o painel."}
FAILED = "Não obtive resposta do Domus. Tente consultar o resultado."
RUNNING = 4


def site(url):
    p = urlsplit(url.strip())
    # host.docker.internal: ponte rodando em outro contêiner deste mesmo computador.
    local = p.hostname in ("127.0.0.1", "localhost", "host.docker.internal")
    if not p.hostname or p.username or p.query or (p.scheme != "https" and not local):
        raise SystemExit("RELAY_URL precisa ser o endereço https do site, sem senha.")
    return url.strip().rstrip("/")


async def handle(client, job, url, token, bridge, voice):
    """Um pedido. Nunca registra pergunta, resposta ou credencial."""
    try:
        r = await client.post(
            bridge + "/voice", json=job, headers={"Authorization": "Bearer " + voice}, timeout=6
        )
        speech = r.json()["speech"] if r.status_code == 200 else SPEECH.get(r.status_code, FAILED)
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        log.warning("Ponte local: %s", type(exc).__name__)
        speech = FAILED
    body = {"request_id": job.get("request_id"), "speech": speech}
    for _ in range(2):
        try:
            r = await client.post(
                url + "/casa/responder/", json=body, headers={"X-Domus-Token": token}, timeout=5
            )
            if r.status_code == 200:
                return
        except httpx.HTTPError as exc:
            log.warning("Resposta ao site: %s", type(exc).__name__)


async def tell(client, state, bridge, voice):
    """Avisa o Studio, para o painel mostrar. Falha aqui não interrompe nada."""
    try:
        await client.post(
            bridge + "/relay", json={"state": state}, headers={"Authorization": "Bearer " + voice}, timeout=3
        )
    except httpx.HTTPError:
        pass


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    url, token = site(os.environ["RELAY_URL"]), os.environ["RELAY_TOKEN"]
    bridge, voice = os.getenv("BRIDGE_URL", "http://studio:8011").rstrip("/"), os.environ["VOICE_TOKEN"]
    tasks, wait, last, told = set(), 1.0, None, 0.0
    async with httpx.AsyncClient(follow_redirects=False) as client:
        while True:
            try:
                r = await client.post(
                    url + "/casa/buscar/", headers={"X-Domus-Token": token}, timeout=8
                )
                r.raise_for_status()
                data = r.json()
                jobs, wait = data["pedidos"], min(max(float(data["espera"]), 0.2), 30)
                state, short = "conectado", "ok"
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                code = getattr(getattr(exc, "response", None), "status_code", None)
                state = "RELAY_TOKEN recusado" if code == 403 else f"sem contato ({code or type(exc).__name__})"
                short = "refused" if code == 403 else "offline"
                jobs, wait = [], min(max(wait, 1) * 2, 60)
            if state != last or time.monotonic() - told > 30:
                notice = asyncio.create_task(tell(client, short, bridge, voice))
                tasks.add(notice)
                notice.add_done_callback(tasks.discard)
                told = time.monotonic()
            if state != last:
                log.info("Site: %s", state)
                last = state
            for job in jobs[:RUNNING]:
                task = asyncio.create_task(handle(client, job, url, token, bridge, voice))
                tasks.add(task)
                task.add_done_callback(tasks.discard)
            await asyncio.sleep(wait)


if __name__ == "__main__":
    asyncio.run(main())
