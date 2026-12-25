"""Migrações 004 e 005 em PostgreSQL real, temporário: atualização, uso, reversão e nova atualização com os dados intactos."""

import asyncio
import unittest
from unittest.mock import patch

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import accounts
from app.core import auth, database
from tests.pg import Postgres


class Migration(unittest.TestCase):
    def setUp(self):
        self.db = Postgres("003")
        self.addCleanup(self.db.close)
        self.pg, self.url, self.alembic = self.db.server, self.db.url, self.db.alembic

    def test_upgrade_use_and_rollback(self):
        self.pg.psql("insert into rooms (id, name) values (gen_random_uuid(), 'sala'); "
                     "insert into system_config (key, value) values ('k', '{\"a\": 1}');")
        self.alembic("upgrade", "head")
        asyncio.run(self.use())
        self.alembic("downgrade", "003")
        self.assertIn("sala", self.pg.psql("select name from rooms;"))
        self.assertIn("(0 rows)", self.pg.psql("select 1 from pg_tables where tablename in ('users', 'auth_tokens', 'events', 'history_settings', 'event_coverage', 'event_sources', 'facts', 'proposals', 'alert_settings', 'alerts', 'device_observations');"))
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
