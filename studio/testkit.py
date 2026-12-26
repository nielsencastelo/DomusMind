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
