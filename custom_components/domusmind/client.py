"""Cliente assíncrono da ponte de voz do Studio (contrato /v2)."""

import asyncio
import time
from typing import Any

import aiohttp

WAIT = 20  # espera por pedido; a ponte aceita até 25 s


class DomusError(Exception):
    """A ponte não respondeu como esperado."""


class DomusAuthError(DomusError):
    """Credencial recusada ou ponte de voz desativada."""


class DomusClient:
    """Fala com a ponte. Não registra perguntas, respostas nem o token."""

    def __init__(self, session: aiohttp.ClientSession, url: str, token: str) -> None:
        self._session = session
        self._url = url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {token}"}

    async def _call(
        self, method: str, path: str, body: dict | None, timeout: float
    ) -> tuple[int, dict[str, Any]]:
        try:
            async with self._session.request(
                method,
                self._url + path,
                json=body,
                headers=self._headers,
                timeout=aiohttp.ClientTimeout(total=timeout),
                allow_redirects=False,
            ) as resp:
                data = await resp.json()
                if not isinstance(data, dict):
                    raise DomusError("resposta inválida")
                return resp.status, data
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise DomusError(type(err).__name__) from err

    async def ping(self) -> dict[str, Any]:
        """Teste autenticado, sem câmera, modelo ou custo."""
        status, data = await self._call("GET", "/v2/ping", None, 8)
        if status in (401, 403):
            raise DomusAuthError
        if status != 200 or not data.get("ok"):
            raise DomusError(f"HTTP {status}")
        return data

    async def ask(self, body: dict[str, Any], timeout: float) -> dict[str, Any]:
        """Envia a pergunta e repete o mesmo request_id até a resposta final.

        A ponte reconhece o request_id: repetir consulta a tarefa, sem nova captura.
        """
        deadline = time.monotonic() + timeout
        while True:
            left = deadline - time.monotonic()
            wait = max(0, min(WAIT, left))
            status, data = await self._call(
                "POST", "/v2/voice", {**body, "wait": wait}, wait + 8
            )
            if "state" not in data:
                if status in (401, 403):
                    raise DomusAuthError
                raise DomusError(f"HTTP {status}")
            if data.get("request_id") != body["request_id"] or data["state"] not in (
                "pending", "completed", "cancelled", "failed", "expired"
            ):
                raise DomusError("resposta incompatível")
            if data["state"] != "pending" or deadline - time.monotonic() < 1:
                return data
            await asyncio.sleep(0.2)

    async def cancel(self, body: dict[str, Any]) -> None:
        """Cancela a tarefa da conversa. Falha aqui não interessa a quem já desistiu."""
        try:
            await self._call(
                "POST",
                "/v2/voice",
                {**body, "action": "cancel", "cancel_id": body["request_id"]},
                5,
            )
        except DomusError:
            pass
