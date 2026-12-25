"""Bridge Chrome's intercepted requests to the actual ASGI app in a disposable WSL namespace."""
import asyncio
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
import httpx
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import accounts
from app.core import database
from app.core.settings import settings
from app.main import create_app
from app.models.db_models import User, AuthToken


async def main(out):
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with engine.begin() as conn:
        for model in (User, AuthToken):
            await conn.run_sync(model.__table__.create)
    database.AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
    settings.auth_required = True
    settings.allowed_origins = sys.argv[1]
    settings.cookie_secure = False
    await accounts.run("criar", "Ana", password="uma senha longa", admin=False)
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    print("ready", file=out, flush=True)
    for line in sys.stdin:
        req = json.loads(line)
        async with httpx.AsyncClient(transport=transport) as client:
            response = await client.request(**req)
            print(json.dumps(dict(status=response.status_code, body=response.text,
                                  headers=dict(response.headers))), file=out, flush=True)
    await engine.dispose()


if __name__ == "__main__":
    output = sys.stdout
    with redirect_stdout(sys.stderr):
        asyncio.run(main(output))
