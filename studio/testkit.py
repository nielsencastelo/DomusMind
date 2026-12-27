"""Ambiente isolado dos testes 1.1: pasta temporária e rede simulada no transporte HTTP."""

import json
import os
import tempfile
from unittest.mock import patch

from cryptography.fernet import Fernet

home = tempfile.TemporaryDirectory()
os.environ.update(
    ADMIN_TOKEN="a" * 40,
    VOICE_TOKEN="b" * 40,
    ASSIST_TOKEN="c" * 40,
    STORAGE_KEY=Fernet.generate_key().decode(),
    DM_HOME=home.name,
    OLLAMA_URL="http://localhost:11434",
    DOMUS_URL="http://localhost:8000",
    HA_URL="http://localhost:8123",
)
import httpx

import server as s
from bank import down


class Shelf:
    """O banco, em listas. test_bank.py confere que o PostgreSQL de verdade responde igual."""

    def __init__(self):
        self.rows, self.off = {}, False

    def check(self):
        if self.off:
            raise down()

    def load(self, kinds):
        self.check()
        return [(r[0], r[1], r[6], r[7]) for r in sorted(self.rows.values(), key=lambda r: (r[2], r[0])) if r[1] in kinds]

    def write(self, rows=(), gone=()):
        self.check()
        for i in gone:
            self.rows.pop(i, None)
        self.rows.update({r[0]: r for r in rows})

    def search(self, kind, owners, start, end, vector, terms, limit):
        self.check()
        mine = [r for r in self.rows.values() if r[1] == kind and r[4] in owners and start <= r[2] <= end]
        like = lambda r: float(r[7] @ vector) if vector is not None and r[7] is not None else 0.0
        near = sorted((r for r in mine if vector is not None and r[7] is not None), key=like, reverse=True)[:limit]
        same = sorted((r for r in mine if set(r[5]) & set(terms)), key=lambda r: (len(set(r[5]) & set(terms)), r[2]), reverse=True)[:limit]
        last = sorted(mine, key=lambda r: r[2], reverse=True)[:limit]
        return [(r[6], like(r)) for r in {r[0]: r for r in near + same + last}.values()]

    def remove(self, kind, session=None, before=None):
        self.check()
        self.rows = {i: r for i, r in self.rows.items() if not (r[1] == kind and session in (None, r[3]) and (before is None or r[2] < before))}

    def page(self, kind, start, end, limit):
        self.check()
        return [r[6] for r in sorted(self.rows.values(), key=lambda r: r[2], reverse=True) if r[1] == kind and start <= r[2] < end][:limit]

    def blank(self):
        self.rows = {i: (*r[:7], None) for i, r in self.rows.items()}

    def bare(self, kind, limit):
        return [r[6] for r in self.rows.values() if r[1] == kind and r[7] is None][:limit]

    def meanings(self, pairs):
        for i, v in pairs:
            if i in self.rows:
                self.rows[i] = (*self.rows[i][:7], v)

    def count(self, kind):
        self.check()
        return sum(r[1] == kind for r in self.rows.values())


def new_diary(shelf=None, legacy=None):
    book = s.recall.Book(shelf or Shelf(), s.vault, b"teste", legacy)
    book.open()
    return book


s.sense = s.meaning.Engine(home.name)  # sem modelo: a busca usa só palavras
s.diary = new_diary()

s.reachable = lambda host, port: True  # as câmeras dos testes não existem na rede
s.STILL = 0  # as imagens dos testes são iguais; test_quiet_scene_waits liga de novo
REAL_CLIENT = httpx.AsyncClient
OFFICE, KITCHEN = "1" * 32, "2" * 32


class Net:
    """Registra toda requisição que sairia do processo e devolve respostas simuladas."""

    def __init__(self, text="Vejo uma caixa.", capabilities=("completion", "vision")):
        self.calls, self.text, self.capabilities = [], text, list(capabilities)
        self.missing = ()
        self.states, self.stuck, self.ollama_down = {}, False, False
        self.gemini = lambda body: httpx.Response(
            200, json={"candidates": [{"content": {"parts": [{"text": self.text}]}}]}
        )

    def handler(self, req):
        body = json.loads(req.content) if req.content else None
        self.calls.append((req.url.host, req.url.path, body))
        path = req.url.path
        if req.url.host == "generativelanguage.googleapis.com":
            return self.gemini(body)
        if self.ollama_down and req.url.port == 11434:
            raise httpx.ConnectError("offline", request=req)
        if path == "/api/tags":
            names = {"gemma3:4b": ["completion", "vision"], "so-texto:1b": ["completion"], "qwen3.5:4b": ["completion", "vision"]}
            return httpx.Response(200, json={"models": [
                dict(name=n, size=3e9, capabilities=c) for n, c in names.items() if n not in self.missing
            ]})
        if path == "/api/show":
            return httpx.Response(200, json={"capabilities": self.capabilities})
        if path == "/api/chat":
            return httpx.Response(200, json={"message": {"content": self.text}})
        if path.startswith("/api/services/"):
            if not self.stuck and "entity_id" in body:
                self.states[body["entity_id"]] = path.rsplit("_", 1)[1]
            return httpx.Response(200, json=[])
        if path == "/api/states":
            return httpx.Response(200, json=[
                dict(entity_id="light.luz", state="off", attributes=dict(friendly_name="Luz")),
                dict(entity_id="sensor.temperatura", state="20"),
            ])
        if path.startswith("/api/states/"):
            return httpx.Response(
                200, json={"state": self.states.get(path.rsplit("/", 1)[1], "off")}
            )
        return httpx.Response(404, json={})

    def paths(self, prefix):
        return [c for c in self.calls if c[1].startswith(prefix)]

    def patch(self):
        return patch.object(
            s.httpx,
            "AsyncClient",
            lambda **k: REAL_CLIENT(transport=httpx.MockTransport(self.handler), **k),
        )


def config(**extra):
    base = dict(
        allow_voice=True,
        allow_camera=True,
        cameras=[
            dict(id="esc", name="Mesa", room="Escritório", kind="synthetic"),
            dict(id="coz", name="Fogão", room="Cozinha", kind="synthetic"),
        ],
        terminals=[
            dict(id="t-esc", name="Echo escritório", room="Escritório", origin=OFFICE,
                 camera=True, cameras=["esc"], entities=True),
            dict(id="t-coz", name="Echo cozinha", room="Cozinha", origin=KITCHEN,
                 camera=True, cameras=["coz"]),
        ],
    )
    return s.Config.model_validate({**base, **extra})


def reset(cfg):
    for store in (s.jobs, s.memory, s.contexts, s.infos, s.seen, s.pending_origins, s.camera_results, s.events):
        store.clear()
    s.work.items.clear()
    s.v1_requests.clear()
    s.cfg = cfg
