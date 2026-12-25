"""Acesso: contas, sessões, terminais e permissão de cada rota."""

import json
import re
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app import accounts
from app.agents import orchestrator as agent
from app.api.v1 import auth, chat
from app.core import database
from app.core.settings import settings
from app.main import create_app
from app.models.db_models import AuthToken, Camera, EventCoverage, EventRow, EventSourceState, HistorySetting, Room, User

PASSWORD = "uma senha longa"
SITE = "http://localhost:3000"
PUBLIC = {("GET", "/api/v1/health"), ("GET", "/api/v1/health/version"), ("GET", "/api/v1/auth/status"), ("POST", "/api/v1/auth/login")}


def api_routes(app):
    """Todas as operações publicadas, pelo próprio OpenAPI."""
    for path, item in app.openapi()["paths"].items():
        for method in item:
            yield method.upper(), re.sub(r"{[^}]*}", "00000000-0000-0000-0000-000000000001", path)


class Auth(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
        self.addAsyncCleanup(engine.dispose)
        async with engine.begin() as conn:
            for t in (Room, Camera, User, AuthToken, HistorySetting, EventRow, EventCoverage, EventSourceState):
                await conn.run_sync(t.__table__.create)
            await conn.exec_driver_sql(
                "create table devices (id char(32), room_id char(32), name text, entity_id text, domain text, "
                "device_type text, config text, created_at text)")
        self.sessions = async_sessionmaker(engine, expire_on_commit=False)
        self.enterContext(patch.object(database, "AsyncSessionLocal", self.sessions))
        self.enterContext(patch.object(settings, "auth_required", True))
        self.enterContext(patch("app.core.auth._N", 2**4))  # custo real: test_migration.py
        auth._failures.clear()
        await accounts.run("criar", "Ana", password=PASSWORD, admin=True)
        await accounts.run("criar", "Bia", password=PASSWORD)
        async with self.sessions.begin() as db:
            db.add(Room(name="sala", cameras=[Camera(name="c", source_url="rtsp://u:segredo@x", username="u", password="segredo")]))
        self.app = create_app()

        async def get_db():
            async with self.sessions() as s:
                yield s

        self.app.dependency_overrides[database.get_db] = get_db

    async def client(self, name="", token="", **headers):
        if token:
            headers["Authorization"] = "Bearer " + token
        c = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app, raise_app_exceptions=False),
            base_url="http://localhost:8000/api/v1/", headers=headers))
        if name:
            r = await c.post("auth/login", json=dict(name=name, password=PASSWORD))
            self.assertEqual(r.status_code, 200, r.text)
        return c

    async def terminal(self, admin, areas=()):
        return (await admin.post("auth/terminals", json=dict(name="Echo", areas=list(areas)))).json()

    async def test_every_route_is_closed_without_identity(self):
        c = await self.client()
        seen = 0
        for method, path in api_routes(self.app):
            if (method, path) in PUBLIC:
                continue
            r = await c.request(method, "http://localhost:8000" + path)
            self.assertEqual((r.status_code, r.json().get("code")), (401, "unauthenticated"), f"{method} {path}")
            seen += 1
        self.assertGreater(seen, 45)

    async def test_member_and_terminal_reach_only_their_routes(self):
        ana, bia = await self.client("Ana"), await self.client("Bia")
        echo = await self.client(token=(await self.terminal(ana))["token"])
        # Sem corpo válido, o que passa da permissão para em 404/405/409/422; nada é executado.
        allowed = {}
        for who, c in (("bia", bia), ("echo", echo)):
            for method, path in api_routes(self.app):
                if (method, path) in PUBLIC or "/auth/logout" in path:
                    continue
                if re.search(r"/vision/(stream|describe)|/devices/ha/|/audio/config$|/chat/history", path) and who == "bia":
                    continue  # abririam câmera ou rede; a regra é conferida abaixo
                r = await c.request(method, "http://localhost:8000" + path)
                if r.status_code != 403:
                    allowed.setdefault(who, set()).add((method, path.removeprefix("/api/v1")))
        self.assertEqual(allowed["echo"], {
            ("POST", "/chat/query"), ("GET", "/auth/me"), ("GET", "/events"), ("POST", "/events/query")})
        zero = "00000000-0000-0000-0000-000000000001"
        self.assertEqual(allowed["bia"], allowed["echo"] | {
            ("POST", "/chat"), ("POST", "/chat/transcribe-file"), ("POST", "/chat/speech"), ("POST", "/chat/speech-audio"),
            ("POST", "/devices/light"), ("GET", "/devices/rooms"), ("GET", "/devices/cameras"),
            ("GET", "/auth/sessions"), ("DELETE", f"/auth/sessions/{zero}"),
            ("GET", "/facts"), ("POST", "/facts"), ("DELETE", "/facts"), ("PUT", f"/facts/{zero}"), ("DELETE", f"/facts/{zero}"),
            ("GET", "/alerts"), ("DELETE", "/alerts"), ("GET", "/alerts/settings"), ("PUT", "/alerts/settings"),
            ("POST", "/alerts/preview"), ("POST", "/alerts/summary"), ("POST", f"/alerts/{zero}/seen")})
        from app.core.auth import level
        self.assertEqual(level("GET", "/api/v1/rota/nova"), "admin")
        self.assertEqual(level("GET", "/api/v1/vision/stream/default"), "member")
        self.assertEqual(level("POST", "/api/v1/chat/query/../../config"), "admin")

    async def test_login_session_and_logout(self):
        c = await self.client()
        for name, password in (("Ana", "errada"), ("ninguem", PASSWORD)):
            r = await c.post("auth/login", json=dict(name=name, password=password))
            self.assertEqual((r.status_code, r.json()), (401, {"detail": "Nome ou senha incorretos.", "code": "bad_credentials"}))
        r = await c.post("auth/login", json=dict(name=" ANA ", password=PASSWORD))
        self.assertEqual({k: r.json()[k] for k in ("name", "role", "home", "areas")}, dict(name="ana", role="admin", home="casa", areas=None))
        cookie = r.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=strict", cookie)
        token = c.cookies[auth.COOKIE]
        async with self.sessions() as db:
            rows = list((await db.execute(select(AuthToken))).scalars())
            self.assertNotIn(token, repr([vars(r) for r in rows]))
            self.assertNotIn(PASSWORD, (await db.execute(select(User.password_hash))).scalars().first())
        self.assertTrue((await c.get("auth/status")).json()["user"])
        self.assertEqual((await c.post("auth/logout")).status_code, 200)
        self.assertFalse(c.cookies)
        stolen = await self.client(token=token)
        self.assertEqual((await stolen.get("auth/me")).status_code, 401)

    async def test_expired_disabled_and_changed_password(self):
        c = await self.client("Bia")
        async with self.sessions.begin() as db:
            await db.execute(update(AuthToken).values(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        self.assertEqual((await c.get("auth/me")).status_code, 401)
        for action in ("senha", "desativar"):
            c = await self.client("Bia")
            await accounts.run(action, "bia", password=PASSWORD)
            self.assertEqual((await c.get("auth/me")).status_code, 401, action)
        r = await c.post("auth/login", json=dict(name="Bia", password=PASSWORD))
        self.assertEqual(r.status_code, 401)
        for bad in (("criar", "ana", PASSWORD), ("criar", "novo", "curta"), ("criar", "a b", PASSWORD), ("senha", "x", PASSWORD)):
            with self.assertRaises(ValueError):
                await accounts.run(bad[0], bad[1], password=bad[2])

    async def test_too_many_tries(self):
        c = await self.client()
        for _ in range(auth.TRIES):
            await c.post("auth/login", json=dict(name="Ana", password="x"))
        r = await c.post("auth/login", json=dict(name="Ana", password=PASSWORD))
        self.assertEqual((r.status_code, r.json()["code"]), (429, "too_many_tries"))
        self.assertGreater(int(r.headers["retry-after"]), 0)
        self.assertEqual((await c.post("auth/login", json=dict(name="Bia", password=PASSWORD))).status_code, 200)

    async def test_other_sites_cannot_use_the_cookie(self):
        c = await self.client("Ana")
        for origin, code in ((SITE, 200), ("http://localhost:8000", 200), ("http://mau.example", 403), ("null", 403)):
            self.assertEqual((await c.get("devices/rooms", headers=dict(Origin=origin))).status_code, code, origin)
        r = await c.get("auth/me", headers=dict(Origin=SITE))
        self.assertEqual(r.headers["access-control-allow-origin"], SITE)
        r = await c.get("auth/me", headers=dict(Origin="http://mau.example"))
        self.assertNotIn("access-control-allow-origin", r.headers)
        r = await c.post("auth/login", json=dict(name="Ana", password=PASSWORD), headers=dict(Origin="http://mau.example"))
        self.assertEqual(r.status_code, 403)

    async def test_terminal_token_is_shown_once_and_revoked(self):
        ana, bia = await self.client("Ana"), await self.client("Bia")
        self.assertEqual((await bia.post("auth/terminals", json=dict(name="x"))).status_code, 403)
        t = await self.terminal(ana, ["sala"])
        echo = await self.client(token=t["token"])
        self.assertEqual((await echo.get("auth/me")).json()["areas"], ["sala"])
        self.assertNotIn("token", (await ana.get("auth/terminals")).json()[0])
        rng = "events?from=2026-12-25T15:00:00Z&to=2026-12-25T17:00:00Z"
        self.assertEqual((await echo.get(rng + "&area=quintal")).json()["code"], "forbidden_area")
        self.assertEqual((await echo.get(rng + "&area=sala")).json()["code"], "history_disabled")
        self.assertEqual((await ana.delete("auth/terminals/" + t["id"])).status_code, 200)
        self.assertEqual((await echo.get("auth/me")).status_code, 401)
        self.assertEqual((await ana.delete("auth/terminals/" + t["id"])).status_code, 404)

    async def test_sessions_belong_to_their_owner(self):
        ana, bia = await self.client("Ana"), await self.client("Bia")
        mine = (await bia.get("auth/sessions")).json()
        self.assertEqual([s["current"] for s in mine], [True])
        self.assertEqual((await ana.delete("auth/sessions/" + mine[0]["id"])).status_code, 404)
        self.assertEqual((await bia.delete("auth/sessions/" + mine[0]["id"])).status_code, 200)
        self.assertEqual((await bia.get("auth/me")).status_code, 401)

    async def test_member_never_sees_camera_credentials(self):
        ana, bia = await self.client("Ana"), await self.client("Bia")
        for path in ("devices/rooms", "devices/cameras"):
            self.assertIn("segredo", (await ana.get(path)).text)
            r = await bia.get(path)
            self.assertEqual(r.status_code, 200)
            self.assertNotIn("segredo", r.text)
            self.assertNotIn("rtsp", r.text)

    async def test_conversations_are_separate_and_terminal_has_no_memory(self):
        ana, bia = await self.client("Ana"), await self.client("Bia")
        echo = await self.client(token=(await self.terminal(ana))["token"])
        states = []

        async def run(state):
            states.append(dict(state))
            return dict(state, final_response="ok", provider_used="mock")

        with patch.object(chat, "query_graph") as graph, patch.object(chat, "session_get", AsyncMock(return_value=[])) as get:
            graph.ainvoke = run
            for c in (ana, bia, echo):
                r = await c.post("chat/query", json=dict(message="oi", session_id="s1"))
                self.assertEqual(r.json()["session_id"], "s1")
            self.assertEqual(len({c.args[0] for c in get.await_args_list}), 3)
        self.assertEqual(len({s["session_id"] for s in states}), 3)
        self.assertEqual([s["no_memory"] for s in states], [False, False, True])
        with patch.object(agent, "session_get", return_value=[]), \
             patch("app.services.rag_service.RAGService.embed", AsyncMock(return_value=None)) as embed:
            await agent._fetch_memory(dict(session_id="x", user_input="oi", no_memory=True))
            embed.assert_not_awaited()
            await agent._fetch_memory(dict(session_id="x", user_input="oi", no_memory=False))
            embed.assert_awaited_once()

    async def test_websocket_needs_a_person(self):
        ana = await self.client("Ana")
        echo = (await self.terminal(ana))["token"]
        cookie = f"{auth.COOKIE}={ana.cookies[auth.COOKIE]}"
        ws = TestClient(self.app, base_url="http://localhost:8000")
        for headers in ({}, {"Authorization": "Bearer " + echo}, {"Cookie": cookie, "Origin": "http://mau.example"}):
            with self.assertRaises(WebSocketDisconnect) as e:
                with ws.websocket_connect("/api/v1/chat/ws/s1", headers=headers):
                    pass
            self.assertEqual(e.exception.code, 1008)
        with ws.websocket_connect("/api/v1/chat/ws/s1", headers={"Cookie": cookie, "Origin": SITE}):
            pass

    async def test_database_failure_closes_the_door(self):
        c = await self.client("Ana")
        with patch.object(database, "AsyncSessionLocal", side_effect=OSError("host secreto")):
            r = await c.get("devices/rooms")
        self.assertEqual((r.status_code, r.json()["code"]), (503, "auth_unavailable"))
        self.assertNotIn("secreto", r.text)

    async def test_off_keeps_old_routes_open_and_new_ones_closed(self):
        with patch.object(settings, "auth_required", False):
            c = await self.client()
            self.assertIn("segredo", (await c.get("devices/cameras")).text)
            self.assertFalse((await c.get("auth/status")).json()["required"])
            rng = "events?from=2026-12-25T15:00:00Z&to=2026-12-25T17:00:00Z"
            for path in (rng, "auth/me", "auth/terminals", "events/settings", "integrations/status"):
                self.assertEqual((await c.get(path)).status_code, 401, path)

    async def test_health_hides_details(self):
        with patch("app.services.ha_service.HAService.ping", return_value=dict(ok=False, message="http://ha.local falhou")), \
             patch("app.core.redis.get_redis", side_effect=OSError("redis://:senha@x")):
            r = await (await self.client()).get("health")
            self.assertEqual(r.status_code, 200)
            self.assertNotIn("senha", r.text)
            self.assertNotIn("ha.local", r.text)
            self.assertIn("ha.local", (await (await self.client("Ana")).get("health")).text)

    async def test_events_contract_while_off(self):
        c = await self.client("Ana")
        url = "events?from={}&to={}".format
        a, b = "2026-12-25T15:00:00Z", "2026-12-25T17:00:00Z"
        self.assertEqual((await c.get(url(a, b))).json()["code"], "history_disabled")
        self.assertEqual((await c.get(url(b, a))).json()["code"], "bad_range")
        self.assertEqual((await c.get(url("2026-12-25T15:00:00", b))).status_code, 422)  # sem fuso
        q = dict(question="O que aconteceu no quintal?", timezone="America/Fortaleza")
        self.assertEqual((await c.post("events/query", json=q)).json()["code"], "history_disabled")
        self.assertEqual((await c.post("events/query", json=dict(q, timezone="Marte"))).json()["code"], "bad_timezone")
        r = await c.put("events/settings", json=dict(enabled=True, retention_days=7))
        self.assertEqual((r.status_code, r.json()["code"]), (409, "no_source"))
        self.assertFalse((await c.get("events/settings")).json()["enabled"])

    async def test_examples_follow_the_contract(self):
        from app.models.events import EventAnswer, EventPage, EventQuestion, Integration

        folder = Path(__file__).resolve().parents[2] / "docs/implementacao"
        d = json.loads((folder / "eventos.exemplo.json").read_text(encoding="utf8"))
        for model, *names in ((EventPage, "lista", "lista_vazia_completa", "lista_vazia_incerta"), (EventQuestion, "pergunta"),
                              (EventAnswer, "resposta", "resposta_sem_area"), (auth.Me, "pessoa")):
            for name in names:
                model.model_validate(d[name], strict=False)
        Integration.model_validate(d["integracoes"][0])
        spec = json.loads((folder / "eventos.openapi.json").read_text(encoding="utf8"))
        live = self.app.openapi()["paths"]
        self.assertEqual(set(spec["paths"]), {p for p in live if re.match("/api/v1/(auth|events|integrations|facts|proposals|alerts)", p)})


if __name__ == "__main__":
    unittest.main()
