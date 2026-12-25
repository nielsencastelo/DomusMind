"""Route intercepted Chrome requests through FastAPI with a disposable database."""
import asyncio
import json
import sys
import statistics
import time
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path("backend").resolve()))
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import accounts
from app.api.v1 import chat
from unittest.mock import AsyncMock
from app.core import database
from app.core.settings import settings
from app.main import create_app
from app.models.db_models import User, AuthToken


async def seed(folder):
    from app.models.db_models import Camera, Room, EventRow
    from app.services import history

    source = Path(folder) / "events.json"
    settings.env = "test"
    settings.events_home = "casa"
    settings.frigate_url = ""
    settings.events_synthetic = str(source)
    settings.events_test_now = "2026-12-25T12:00:00Z"
    async with database.AsyncSessionLocal() as db:
        db.add(Room(name="quintal", cameras=[Camera(name="fundos", source_url="synthetic")]))
        await db.commit()
        await history.change_settings(db, "casa", True, 7)
    settings.events_test_now = "2026-12-25T17:00:00Z"
    events = [
        dict(id="demo_381", camera="fundos", label="cat", start="2026-12-25T16:15:00Z"),
        dict(id="private_neighbor", camera="fundos", label="dog", start="2026-12-25T16:20:00Z", home="outra"),
    ]
    coverage = [dict(camera="fundos", start="2026-12-25T16:00:00Z", end="2026-12-25T16:30:00Z")]
    for _ in range(2):
        source.write_text(json.dumps(dict(events=events, coverage=coverage)))
        assert await history.sync(database.AsyncSessionLocal) == "ok"
        events[0]["end"] = "2026-12-25T16:16:00Z"
    async with database.AsyncSessionLocal() as db:
        rows = list((await db.scalars(select(EventRow))).all())
        assert sorted(r.home for r in rows) == ["casa","outra"]
        assert next(r for r in rows if r.home == "casa").ended_at is not None


async def seed_home():
    """Two people, outdoor lights and a Home Assistant that refuses writes."""
    from app.models.db_models import Device, Room
    from app.services import facts, ha_reader

    await accounts.run("criar", "Bia", password="uma senha longa", admin=False)
    async with database.AsyncSessionLocal() as db:
        db.add_all([
            Room(name="quintal", devices=[Device(name="Refletor", entity_id="light.quintal", domain="light", device_type="light")]),
            Room(name="sala", devices=[Device(name="Lustre", entity_id="light.sala", domain="light", device_type="light")]),
        ])
        await db.commit()

    def answer(req):
        assert req.method == "GET", "write attempted"
        return httpx.Response(200, json=dict(state="on"))

    real = httpx.AsyncClient
    ha_reader.httpx = type("H", (), dict(AsyncClient=staticmethod(lambda **k: real(transport=httpx.MockTransport(answer), **k))))
    settings.hass_url, settings.hass_token = "http://homeassistant:8123", "synthetic"
    facts.embedding = AsyncMock(return_value=None)


async def main(out, pg, folder):
    if pg:
        engine = create_async_engine(pg.url)
    else:
        engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
        async with engine.begin() as conn:
            for model in (User, AuthToken):
                await conn.run_sync(model.__table__.create)
    database.AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
    settings.auth_required = True
    chat.agent_graph = AsyncMock()
    chat.agent_graph.ainvoke.side_effect = AssertionError("unexpected model call")
    settings.allowed_origins = sys.argv[1]
    settings.cookie_secure = False
    try:
        await accounts.run("criar", "Ana", password="uma senha longa", admin="--home" in sys.argv)
        if "--home" in sys.argv:
            await seed_home()
        if "--history" in sys.argv:
            await seed(folder)
        transport = httpx.ASGITransport(app=create_app())
        print("ready", file=out, flush=True)
        for line in sys.stdin:
            req = json.loads(line)
            async with httpx.AsyncClient(transport=transport) as client:
                response = await client.request(**req)
                if "--history" in sys.argv and req["url"].endswith("/events/query") and response.status_code == 200:
                    params = json.loads(req["content"])
                    answer = await client.post(req["url"].replace("/events/query","/chat"),
                        headers=req["headers"], json=dict(message=params["question"],timezone=params["timezone"]))
                    assert answer.status_code == 200 and answer.json()["provider_used"] == "historico"
                    assert answer.json()["response"] == response.json()["answer"]
                    if "--measure" in sys.argv:
                        samples = []
                        for index in range(23):
                            start = time.perf_counter()
                            repeat = await client.request(**req)
                            if index >= 3:
                                samples.append((time.perf_counter()-start)*1000)
                            assert repeat.json() == response.json()
                        print("ASGI ms, n=20, warmup=3, median=%.2f, p95=%.2f" %
                              (statistics.median(samples), sorted(samples)[18]), file=sys.stderr)
                print(json.dumps(dict(status=response.status_code, body=response.text,
                                      headers=dict(response.headers))), file=out, flush=True)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    output = sys.stdout
    with redirect_stdout(sys.stderr), TemporaryDirectory() as folder:
        pg = None
        if {"--history", "--disabled", "--home"} & set(sys.argv):
            from tests.pg import Postgres
            pg = Postgres()
        try:
            asyncio.run(main(output, pg, folder))
        finally:
            if pg:
                pg.close()
