"""Fontes de eventos, somente leitura. Frigate 0.18 e, só com ENV=test, um arquivo sintético."""

import ipaddress
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol
from urllib.parse import urlsplit

import httpx

from app.core.settings import settings

PAGE, MAX_PAGES = 100, 20


class SourceError(Exception):
    """Falha em texto que pode ir à tela: sem endereço nem credencial."""


@dataclass
class Raw:
    id: str
    camera: str
    label: str
    start: datetime
    end: datetime | None = None
    home: str | None = None  # só o arquivo sintético preenche


@dataclass
class Batch:
    events: list[Raw]
    live: set[str]  # câmeras que estão detectando agora
    read_to: datetime | None = None  # preenchido se ainda há mais para ler
    coverage: list[tuple[str, datetime, datetime]] = field(default_factory=list)  # só o sintético


class EventSource(Protocol):
    name: str
    simulated: bool

    async def fetch(self, after: datetime, now: datetime) -> Batch: ...


def local_url(url: str) -> bool:
    """O histórico só fala com a rede da casa."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    if parts.scheme not in ("http", "https") or not host:
        return False
    try:
        ip = ipaddress.ip_address(host)
        return (ip.is_private or ip.is_loopback) and not (ip.is_link_local or ip.is_unspecified)
    except ValueError:
        return "." not in host or host.endswith((".local", ".lan", ".home.arpa", ".internal"))


def _label(value) -> str:
    return " ".join(re.sub(r"[^\w -]", " ", str(value)).split())[:50] or "desconhecido"


class Frigate:
    name, simulated = "frigate", False

    def __init__(self, url: str):
        if not local_url(url):
            raise SourceError("O endereço do Frigate precisa ser da rede local.")
        self.url = url.rstrip("/")

    async def _get(self, client: httpx.AsyncClient, path: str, **params):
        try:
            r = await client.get(self.url + path, params=params)
            if r.status_code in (401, 403):
                raise SourceError("O Frigate pediu login. Use a porta interna 5000, só na rede local.")
            if r.status_code != 200:
                raise SourceError(f"O Frigate respondeu {r.status_code}.")
            return r.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SourceError("O Frigate não respondeu.") from exc

    async def fetch(self, after: datetime, now: datetime) -> Batch:
        async with httpx.AsyncClient(timeout=8, trust_env=False, follow_redirects=False) as client:
            stats = await self._get(client, "/api/stats")
            found: dict[str, Raw] = {}
            at, more = after.timestamp(), True
            for _ in range(MAX_PAGES):
                page = await self._get(client, "/api/events", after=at, limit=PAGE, sort="date_asc")
                if not isinstance(page, list):
                    raise SourceError("Resposta inesperada do Frigate.")
                starts = [e["start_time"] for e in page if isinstance(e, dict) and isinstance(e.get("start_time"), (int, float))]
                for e in page:
                    if raw := self._parse(e):
                        found[raw.id] = raw
                more = len(page) >= PAGE
                if not more or not starts:
                    break
                # `after` é exclusivo: recua 1 ms para não perder eventos do mesmo instante.
                step = max(starts) - 0.001
                if step <= at:
                    raise SourceError("Eventos demais no mesmo instante no Frigate.")
                at = step
        return Batch(list(found.values()), self._live(stats, now), datetime.fromtimestamp(at, timezone.utc) if more else None)

    @staticmethod
    def _parse(e) -> Raw | None:
        """sub_label, placa e descrição podem conter nomes de pessoas: não saem daqui."""
        try:
            if e.get("false_positive"):
                return None
            when = lambda v: datetime.fromtimestamp(float(v), timezone.utc)
            return Raw(str(e["id"])[:200], str(e["camera"]), _label(e["label"]), when(e["start_time"]),
                       when(e["end_time"]) if e.get("end_time") else None)
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError, OSError):
            return None

    @staticmethod
    def _live(stats, now: datetime) -> set[str]:
        try:
            if abs(now.timestamp() - stats["service"]["last_updated"]) > 120:
                return set()
            return {
                name for name, c in stats["cameras"].items()
                if c.get("camera_fps", 0) > 0 and c.get("detection_enabled", True)
            }
        except (AttributeError, KeyError, TypeError):
            return set()


class Synthetic:
    """{"offline": false, "events": [{"id", "camera", "label", "start", "end", "home"}], "coverage": [{"camera", "start", "end"}]}"""

    name, simulated = "synthetic", True

    def __init__(self, path: str):
        self.path = Path(path)

    async def fetch(self, after: datetime, now: datetime) -> Batch:
        d = json.loads(self.path.read_text(encoding="utf8"))
        if d.get("offline"):
            raise SourceError("Fonte simulada fora do ar.")
        when = lambda v: datetime.fromisoformat(v) if v else None
        return Batch(
            [Raw(e["id"], e["camera"], _label(e["label"]), when(e["start"]), when(e.get("end")), e.get("home")) for e in d.get("events", [])],
            set(), None, [(c["camera"], when(c["start"]), when(c["end"])) for c in d.get("coverage", [])],
        )


def configured() -> EventSource | None:
    if settings.env == "test" and settings.events_synthetic:
        return Synthetic(settings.events_synthetic)
    return Frigate(settings.frigate_url) if settings.frigate_url else None


def now() -> datetime:
    """Relógio do histórico. Só os testes podem fixá-lo."""
    if settings.env == "test" and settings.events_test_now:
        return datetime.fromisoformat(settings.events_test_now).astimezone(timezone.utc)
    return datetime.now(timezone.utc)
