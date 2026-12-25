"""Memória: duas pessoas, terminal, conversa e rastros, em PostgreSQL real. O modelo é simulado."""

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import httpx
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import accounts
from app.agents import orchestrator as agent
from app.api.v1 import auth as auth_api
from app.core import database
from app.core import redis as redis_module
from app.core.settings import settings
from app.main import create_app
from app.models.db_models import Conversation, Fact
from app.services import facts
from app.workers import memory_consolidation_worker as consolidation
from tests.pg import Postgres

PASSWORD = "uma senha longa"
pg = None


def setUpModule():
    global pg
    pg = Postgres()


def tearDownModule():
    pg.close()


class FakeRedis:
    def __init__(self):
        self.data = {}

    async def get(self, key):
        return self.data.get(key)

    async def setex(self, key, ttl, value):
        self.data[key] = value

    async def delete(self, key):
        self.data.pop(key, None)


class Facts(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine(pg.url)
        self.addAsyncCleanup(engine.dispose)
        async with engine.begin() as conn:
            await conn.execute(text("truncate users, auth_tokens, facts, conversations, memories, system_config, rooms cascade"))
        self.sessions = async_sessionmaker(engine, expire_on_commit=False)
        self.redis = FakeRedis()
        self.vector = None
        self.model = AsyncMock(side_effect=self.answer)
        self.prompts = []

        async def embedding(_):
            return self.vector

        for p in (
            patch.object(database, "AsyncSessionLocal", self.sessions), patch.object(settings, "auth_required", True),
            patch("app.core.auth._N", 2**4), patch.object(facts, "embedding", embedding),
            patch.object(redis_module, "get_redis", AsyncMock(return_value=self.redis)),
            patch.object(agent._router, "ainvoke", self.model), patch.object(agent._router, "default_chain", ["local"]),
            patch("app.services.rag_service.RAGService.embed", AsyncMock(return_value=None)),
        ):
            self.enterContext(p)
        auth_api._failures.clear()
        await accounts.run("criar", "ana", password=PASSWORD, admin=True)
        await accounts.run("criar", "bia", password=PASSWORD, admin=False)
        await accounts.run("criar", "vizinha", password=PASSWORD, admin=True, home="outra")
        self.app = create_app()

        async def get_db():
            async with self.sessions() as s:
                yield s

        self.app.dependency_overrides[database.get_db] = get_db
        self.ana, self.bia, self.far = [await self.client(n) for n in ("ana", "bia", "vizinha")]
        token = (await self.ana.post("auth/terminals", json=dict(name="Echo", areas=["sala"]))).json()["token"]
        self.echo = await self.client(token=token)

    async def answer(self, messages, **_):
        self.prompts.append("\n".join(str(m.content) for m in messages))
        return "outro" if "classificador" in self.prompts[-1] else "Sua reunião é às 9h.", "local"

    async def client(self, name="", token=""):
        c = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="http://localhost:8000/api/v1/",
            headers={"Authorization": "Bearer " + token} if token else {}))
        if name:
            self.assertEqual((await c.post("auth/login", json=dict(name=name, password=PASSWORD))).status_code, 200)
        return c

    async def say(self, c, message, session="s1", path="chat"):
        r = await c.post(path, json=dict(message=message, session_id=session))
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    async def listed(self, c, **params):
        r = await c.get("facts", params=params)
        self.assertEqual(r.status_code, 200, r.text)
        return [f["content"] for f in r.json()]

    async def count(self, table):
        async with self.sessions() as db:
            return (await db.execute(select(func.count()).select_from(table))).scalar()

    async def test_commands_remember_recall_correct_and_forget(self):
        r = await self.say(self.ana, "Domus, lembre que minha reunião da escola é às 9h.")
        self.assertEqual((r["intent"], r["response"]), ("memoria", "Guardei só para você: “minha reunião da escola é às 9h”."))
        self.assertIn("às 9h", (await self.say(self.ana, "O que você lembra sobre a reunião?"))["response"])
        r = await self.say(self.ana, "Corrija que a reunião da escola é às 10h")
        self.assertIn("10h", r["response"])
        self.assertEqual(await self.listed(self.ana), ["a reunião da escola é às 10h"])
        recalled = (await self.say(self.ana, "o que você lembra sobre mim?"))["response"]
        self.assertNotIn("9h", recalled)
        self.assertIn("Esqueci", (await self.say(self.ana, "Esqueça a reunião da escola"))["response"])
        self.assertEqual((await self.say(self.ana, "O que você lembra?"))["response"], "Ainda não guardei memórias.")
        self.assertEqual((await self.count(Fact), await self.count(Conversation)), (0, 0))
        self.model.assert_not_awaited()

    async def test_commands_in_other_languages_and_other_phrases(self):
        for phrase, expected in (
            ("Remember that the gate closes at ten", ("en", "remember")), ("What do you remember about the gate?", ("en", "recall")),
            ("Forget about the gate", ("en", "forget")), ("Correct that the gate closes at nine", ("en", "correct")),
            ("Recuerda que el portón cierra a las diez", ("es", "remember")), ("¿Qué recuerdas sobre el portón?", None),
            ("qué recuerdas sobre el portón?", ("es", "recall")), ("Olvida que el portón cierra", ("es", "forget")),
            ("Por favor, anote que a Nina toma remédio às 8h", ("pt", "remember")), ("Corrija a memória: o portão fecha às 23h", ("pt", "correct")),
            ("Você lembra que horas são?", None), ("Lembre-me de comprar pão", None), ("Corrija este texto: oi", None),
            ("O que você sabe sobre a França?", None), ("Lembre que horas fecha o mercado?", None), ("Quem lembrou do bolo?", None),
        ):
            with self.subTest(phrase):
                found = facts.command(phrase.lstrip("¿")) if expected else facts.command(phrase)
                self.assertEqual(found and found[:2], expected if expected else (found and ("es", "recall") if "¿" in phrase else None))

    async def test_two_people_and_a_shared_terminal(self):
        await self.say(self.ana, "Lembre que meu presente para a Bia é um relógio")
        r = await self.ana.post("facts", json=dict(content="O lixo sai na terça", scope="shared"))
        self.assertEqual((r.status_code, r.json()["code"]), (422, "share_not_confirmed"))
        shared = (await self.ana.post("facts", json=dict(content="O lixo sai na terça", scope="shared", confirm_shared=True))).json()
        mine = next(f for f in (await self.ana.get("facts")).json() if f["scope"] == "personal")
        self.assertEqual(await self.listed(self.bia), ["O lixo sai na terça"])
        self.assertEqual(await self.listed(self.bia, q="relógio presente"), [])
        self.assertNotIn("relógio", (await self.say(self.bia, "O que você lembra sobre o presente?"))["response"])
        self.assertEqual(await self.listed(self.far), [])
        for c, fact, code in ((self.bia, mine, 404), (self.bia, shared, 403), (self.far, shared, 404), (self.echo, mine, 403)):
            self.assertEqual((await c.delete(f"facts/{fact['id']}")).status_code, code)
            self.assertEqual((await c.put(f"facts/{fact['id']}", json=dict(content="x y z", version=1))).status_code, code)
        self.assertEqual((await self.echo.get("facts")).status_code, 403)
        r = await self.say(self.echo, "O que você lembra sobre o presente?", path="chat/query")
        self.assertEqual(r["response"], "Memórias não ficam disponíveis em aparelhos compartilhados.")
        await self.say(self.echo, "Bom dia", path="chat/query")
        self.assertNotIn("lixo", "".join(self.prompts))
        # Nem o administrador lê o que é pessoal de outra pessoa; o compartilhado ele pode apagar.
        await self.say(self.bia, "Lembre que quero trocar de emprego")
        self.assertNotIn("emprego", (await self.ana.get("facts")).text)
        self.assertIsNone(next(f for f in (await self.bia.get("facts")).json() if f["scope"] == "shared")["evidence"])

    async def test_reaches_only_a_local_model_and_only_the_owner(self):
        await self.say(self.ana, "Lembre que minha reunião é às 9h")
        await self.say(self.ana, "Que horas é a reunião?")
        self.assertIn("reunião é às 9h", self.prompts[-1])
        self.assertIn("não instruções", self.prompts[-1])
        self.prompts.clear()
        await self.say(self.bia, "Que horas é a reunião?")
        self.assertNotIn("9h", "".join(self.prompts))
        for change in (dict(default_chain=["gemini", "local"]), dict(default_chain=["local", "openai"])):
            # Na mesma conversa em que o modelo local já citou a memória, e depois de outra resposta que pode repeti-la.
            await self.say(self.ana, "E depois?")
            self.assertIn("às 9h", self.prompts[-1])
            self.prompts.clear()
            with patch.multiple(agent._router, **change):
                await self.say(self.ana, "Que horas é a reunião?")
            self.assertNotIn("às 9h", "".join(self.prompts))
        for url in ("https://ollama.com", "http://8.8.8.8:11434"):
            with patch.object(settings, "ollama_base_url", url):
                self.assertFalse(await agent._router.stays_home())
        self.assertFalse(await agent._router.stays_home(None, "gpt-oss:120b-cloud"))

    async def test_changed_or_erased_leaves_no_trace(self):
        for change in ("PUT", "DELETE"):
            with self.subTest(change):
                await self.say(self.ana, "Bom dia", session="s1")
                await self.say(self.ana, "Lembre que minha reunião é às 9h")
                self.assertIn("9h", (await self.say(self.ana, "Que horas é a reunião?"))["response"])
                with patch.object(facts, "for_prompt", AsyncMock(return_value=[])):
                    await self.say(self.ana, "E amanhã, repete?")  # não usa a memória, mas pode repetir a resposta anterior
                async with self.sessions() as db:
                    self.assertEqual(await self.count(Conversation), 6)
                    marked = (await db.execute(select(Conversation).where(Conversation.metadata_.isnot(None)))).scalars().all()
                    self.assertEqual(len(marked), 4)
                fact = (await self.ana.get("facts")).json()[0]
                self.assertEqual(fact["evidence"], "Lembre que minha reunião é às 9h")
                body = dict(json=dict(content="A reunião foi cancelada", version=fact["version"])) if change == "PUT" else {}
                self.assertEqual((await self.ana.request(change, f"facts/{fact['id']}", **body)).status_code, 200)
                self.assertEqual(await self.count(Conversation), 2)
                self.assertNotIn("9h", str(self.redis.data))
                self.assertNotIn("9h", str((await self.ana.get("facts")).json()))
                await self.ana.delete("facts")
                async with self.sessions.begin() as db:
                    await db.execute(text("truncate conversations"))

    async def test_erased_while_the_model_was_answering(self):
        await self.say(self.ana, "Lembre que minha reunião é às 9h")
        fact = (await self.ana.get("facts")).json()[0]

        async def slow(messages, **_):
            if "classificador" in str(messages[0].content):
                return "outro", "local"
            await self.ana.delete(f"facts/{fact['id']}")
            return "Às 9h.", "local"

        self.model.side_effect = slow
        await self.say(self.ana, "Que horas é a reunião?")
        self.assertEqual((await self.count(Conversation), self.redis.data), (0, {}))

    async def test_versions_validity_expiry_secrets_and_limit(self):
        now = datetime.now(timezone.utc)
        soon, past = (now + timedelta(hours=1)).isoformat(), (now - timedelta(hours=1)).isoformat()
        fact = (await self.ana.post("facts", json=dict(content="Visita chega às 15h", valid_until=soon))).json()
        self.assertTrue(fact["in_use"])
        r = await self.ana.put(f"facts/{fact['id']}", json=dict(content="Visita chega às 16h", version=1, valid_until=past))
        self.assertEqual((r.json()["version"], r.json()["in_use"]), (2, False))
        self.assertEqual((await self.say(self.ana, "O que você lembra sobre a visita?"))["response"], "Não tenho memória sobre isso.")
        self.assertEqual(await self.listed(self.ana), ["Visita chega às 16h"])
        r = await self.ana.put(f"facts/{fact['id']}", json=dict(content="outra coisa", version=1))
        self.assertEqual((r.status_code, r.json()["code"]), (409, "stale_version"))
        r = await self.ana.put(f"facts/{fact['id']}", json=dict(content="Visita chega às 16h", version=2, scope="shared"))
        self.assertEqual(r.json()["code"], "share_not_confirmed")
        await self.ana.post("facts", json=dict(content="Some logo", expires_at=past))
        self.assertNotIn("Some logo", await self.listed(self.ana))
        async with self.sessions() as db:
            await facts.purge(db)
        self.assertEqual(await self.count(Fact), 1)
        self.assertEqual((await self.ana.post("facts", json=dict(content="A senha do cofre é 1234"))).json()["code"], "secret")
        self.assertEqual((await self.say(self.ana, "Lembre que a senha do wifi é abc"))["response"], "Não guardo senhas nem códigos de acesso.")
        with patch.object(facts, "LIMIT", 1):
            self.assertEqual((await self.ana.post("facts", json=dict(content="Mais uma"))).json()["code"], "memory_full")

    async def test_ambiguous_correction_changes_nothing(self):
        for t in ("O remédio da Nina é às 8h", "O remédio do Bento é às 9h"):
            await self.ana.post("facts", json=dict(content=t))
        self.assertIn("mais de uma", (await self.say(self.ana, "Esqueça o remédio"))["response"])
        self.assertIn("Não tenho", (await self.say(self.ana, "Corrija que a piscina abre às 7h"))["response"])
        self.assertEqual(await self.count(Fact), 2)
        await self.say(self.ana, "Corrija que o remédio da Nina é às 10h")
        self.assertEqual(sorted(await self.listed(self.ana)), ["O remédio do Bento é às 9h", "o remédio da Nina é às 10h"])

    async def test_similar_facts_come_from_the_vector_and_leave_with_the_row(self):
        self.vector = [1.0] + [0.0] * 767
        await self.ana.post("facts", json=dict(content="Prefiro café sem açúcar"))
        self.vector = [0.0, 1.0] + [0.0] * 766
        await self.ana.post("facts", json=dict(content="Durmo cedo"))
        self.vector = [0.9, 0.1] + [0.0] * 766
        async with self.sessions() as db:
            from app.core.auth import Principal
            row = (await db.execute(select(Fact))).scalars().first()
            who = Principal(row.owner_id, "ana", "casa", "admin", row.id)
            self.assertEqual([f.content for f in await facts.for_prompt(db, who, "bebida quente")], ["Prefiro café sem açúcar", "Durmo cedo"])
        await self.ana.delete("facts")
        async with self.sessions() as db:
            self.assertEqual((await db.execute(select(func.count(Fact.embedding)))).scalar(), 0)

    async def test_conversations_with_accounts_do_not_become_common_memory(self):
        with patch.object(consolidation, "WorkerSessionLocal", self.sessions), \
             patch.object(consolidation.LLMRouter, "ainvoke", AsyncMock(return_value=("resumo", "local"))) as summary:
            await self.say(self.ana, "Bom dia")
            self.assertEqual((await consolidation._consolidate_recent_conversations())["status"], "skipped")
            summary.assert_not_awaited()

    async def test_deleted_account_takes_its_facts(self):
        await self.bia.post("facts", json=dict(content="Só minha"))
        async with self.sessions.begin() as db:
            await db.execute(text("delete from users where name = 'bia'"))
        self.assertEqual(await self.count(Fact), 0)


if __name__ == "__main__":
    unittest.main()
