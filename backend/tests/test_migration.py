"""Migração 004 em PostgreSQL real, temporário: atualização, uso, reversão e nova atualização com os dados intactos."""

import asyncio
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pgserver
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import accounts
from app.core import auth, database

ROOT = Path(__file__).resolve().parents[1]


class Migration(unittest.TestCase):
    def setUp(self):
        folder = tempfile.mkdtemp(prefix="dmpg")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        self.pg = pgserver.get_server(folder, cleanup_mode="stop")
        self.addCleanup(self.pg.cleanup)
        self.url = f"postgresql+asyncpg://postgres@/postgres?host={folder}"

    def alembic(self, *args):
        r = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=ROOT, text=True, capture_output=True,
                           env=dict(os.environ, DATABASE_URL=self.url))
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])

    def test_upgrade_use_and_rollback(self):
        self.alembic("upgrade", "003")
        self.pg.psql("insert into rooms (id, name) values (gen_random_uuid(), 'sala'); "
                     "insert into system_config (key, value) values ('k', '{\"a\": 1}');")
        self.alembic("upgrade", "head")
        asyncio.run(self.use())
        self.alembic("downgrade", "003")
        self.assertIn("sala", self.pg.psql("select name from rooms;"))
        self.assertIn("(0 rows)", self.pg.psql("select 1 from pg_tables where tablename in ('users', 'auth_tokens');"))
        self.alembic("upgrade", "head")
        self.assertIn('"a": 1', self.pg.psql("select value from system_config;"))

    async def use(self):
        """Contas e tokens pelos modelos do app: colunas e tipos precisam bater com a migração."""
        engine = create_async_engine(self.url)
        try:
            with patch.object(database, "AsyncSessionLocal", async_sessionmaker(engine, expire_on_commit=False)):
                await accounts.run("criar", "ana", password="uma senha longa", admin=True)
                self.assertIn("ana  admin  casa", await accounts.run("listar"))
                async with database.AsyncSessionLocal() as db:
                    token, _ = await auth.issue(db, kind="terminal", home="casa", name="Echo", areas=["sala"])
                    old, _ = await auth.issue(db, kind="terminal", home="casa", name="Velho", areas=[], days=-1)
                    names = (await db.execute(text("select token_hash from auth_tokens"))).scalars().all()
                self.assertNotIn(token, names)

                class Conn:
                    cookies = {}

                    def __init__(self, t):
                        self.headers = {"authorization": "Bearer " + t}

                self.assertEqual((await auth.identify(Conn(token))).areas, ("sala",))
                self.assertIsNone(await auth.identify(Conn(old)))
        finally:
            await engine.dispose()


if __name__ == "__main__":
    unittest.main()
