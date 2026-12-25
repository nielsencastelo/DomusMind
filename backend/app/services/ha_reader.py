"""Leitura do Home Assistant para sugestões e alertas. Só GET de aparelhos cadastrados; não existe caminho de escrita aqui."""

import re

import httpx

from app.core.settings import settings
from app.services.event_sources import local_url

ENTITY = re.compile(r"[a-z_]+\.[a-z0-9_]+")


async def states(entities: list[str]) -> dict[str, str] | None:
    """entidade -> estado. None se não deu para ler; entidade sem resposta fica de fora."""
    if not settings.hass_token or not local_url(settings.hass_url):
        return None
    found = {}
    try:
        async with httpx.AsyncClient(
            base_url=settings.hass_url.rstrip("/"), timeout=5, headers={"Authorization": f"Bearer {settings.hass_token}"},
        ) as client:
            for entity in entities:
                if not ENTITY.fullmatch(entity):
                    continue
                r = await client.get(f"/api/states/{entity}")
                if r.status_code == 404:
                    continue
                r.raise_for_status()
                found[entity] = str(r.json()["state"])[:50]
    except Exception:
        return None
    return found
