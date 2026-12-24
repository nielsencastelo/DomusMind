import unittest
from unittest.mock import AsyncMock, Mock, patch

import httpx
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.agents import orchestrator as agent
from app.api.v1 import chat, vision
from app.core import database
from app.models.db_models import Camera, Room
from app.repositories.room_repo import CameraLookupError, RoomRepository
from app.services.vision_service import VisionService


class VoiceRoutes(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine("sqlite+aiosqlite://")
        self.addAsyncCleanup(engine.dispose)
        async with engine.begin() as conn:
            for table in (Room.__table__, Camera.__table__):
                await conn.run_sync(table.create)
        self.sessions = async_sessionmaker(engine)
        async with self.sessions.begin() as db:
            db.add_all([
                Room(name="sala", cameras=[
                    Camera(name="central", source_url="fake-global", is_default=True)
                ]),
                Room(name="office", friendly_name="Escritório", cameras=[
                    Camera(name="mesa", source_url="fake-office")
                ]),
                Room(name="vazio"),
                Room(name="duplo", cameras=[
                    Camera(name="lateral", source_url="fake-a"),
                    Camera(name="lateral", source_url="fake-b"),
                ]),
            ])

        async def get_db():
            async with self.sessions() as session:
                yield session

        app = FastAPI()
        app.dependency_overrides[database.get_db] = get_db
        for router in (chat.router, vision.router):
            app.include_router(router, prefix="/api/v1")
        self.client = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1/"
        ))
        self.enterContext(patch.object(database, "AsyncSessionLocal", self.sessions))
        self.enterContext(patch.object(VisionService, "_open_cap", side_effect=AssertionError))

    async def test_unknown_and_ambiguous_targets(self):
        with patch.object(RoomRepository, "get_global_default_camera") as default, \
             patch.object(VisionService, "describe") as describe, \
             patch.object(VisionService, "mjpeg_frames") as stream:
            for name in ("inexistente", "vazio", "duplo", "lateral", " "):
                with self.subTest(name=name):
                    response = await self.client.post("vision/describe", json={"room": name})
                    self.assertEqual(response.status_code, 404)
                    response = await self.client.get(f"vision/stream/{name}")
                    self.assertEqual(response.status_code, 404)
            default.assert_not_awaited()
            describe.assert_not_awaited()
            stream.assert_not_called()

    async def test_stream_and_description(self):
        with patch.object(VisionService, "describe", return_value="ok") as describe, \
             patch.object(VisionService, "mjpeg_frames", side_effect=lambda src: iter([src.encode()])):
            for name in ("office", "Escritório", "MESA", None):
                expected = "fake-office" if name else "fake-global"
                response = await self.client.get(f"vision/stream/{name or 'default'}")
                self.assertEqual(response.text, expected)
                response = await self.client.post("vision/describe", json={"room": name})
                self.assertEqual(response.status_code, 200)
                describe.assert_awaited_with(expected)

    async def test_lookup_failure_never_uses_default(self):
        with patch.object(RoomRepository, "get_camera_by_name", side_effect=RuntimeError("secret")):
            response = await self.client.post("vision/describe", json={"room": "office"})
            self.assertEqual(response.status_code, 503)
            self.assertNotIn("secret", response.text)
            with self.assertRaises(RuntimeError):
                await VisionService().describe(camera_name="office")

    async def test_service_resolution(self):
        with patch("app.services.vision_service._get_vision_config", return_value={
            "provider": "ollama", "ollama_base_url": "fake", "ollama_model": "test"
        }), patch.object(VisionService, "ollama_describe", return_value="ok") as infer:
            for name in ("inexistente", "lateral", ""):
                with self.assertRaises(CameraLookupError):
                    await VisionService().describe(camera_name=name)
            infer.assert_not_awaited()
            for name in ("office", "mesa", None):
                await VisionService().describe(camera_name=name)
                infer.assert_awaited_with("fake-office" if name else "fake-global", "fake", "test")
            infer.side_effect = RuntimeError("secret")
            self.assertNotIn("secret", await VisionService().describe(camera_name="mesa"))

    async def test_camera_read_failure(self):
        cap = Mock()
        cap.read.return_value = False, None
        service = VisionService()
        with patch.object(service, "_open_cap", return_value=cap), patch.object(service, "_get_model"):
            self.assertIn("Não foi possível", service.yolo_describe("fake", frames=1))
            cap.release.assert_called_once()

    async def test_extraction(self):
        with patch.object(agent._router, "ainvoke") as model, \
             patch.object(agent._vision, "describe", return_value="ok") as describe:
            for raw in ("sala", "mesa", "AMBIGUOUS", "ala"):
                model.return_value = raw, "mock"
                state = await agent._run_vision({"user_input": "Veja a antessala"})
                self.assertIn("final_response", state)
            model.return_value = "NONE", "mock"
            state = await agent._run_vision({"user_input": "Veja a câmera da garagem"})
            self.assertIn("final_response", state)
            model.side_effect = TimeoutError()
            await agent._run_vision({"user_input": "Veja a mesa"})
            describe.assert_not_awaited()
            model.side_effect = None
            for raw in ("Escritório", "mesa", "NONE"):
                model.return_value = raw, "mock"
                await agent._run_vision({"user_input": f"Veja {raw.lower()}!" if raw != "NONE" else "Veja"})
                describe.assert_awaited_with(camera_name=None if raw == "NONE" else raw)

    def mock_chat(self):
        self.enterContext(patch.object(agent, "_agent_llm_options", return_value={}))
        self.enterContext(patch.object(agent, "session_append"))
        self.enterContext(patch.object(agent, "session_get", return_value=[]))
        self.enterContext(patch.object(chat, "session_get", return_value=[]))
        self.enterContext(patch("app.services.rag_service.RAGService.embed", return_value=None))
        self.enterContext(patch("app.repositories.conversation_repo.ConversationRepository.save"))
        return self.enterContext(patch.object(agent._router, "ainvoke", new_callable=AsyncMock))

    async def test_query_graph(self):
        self.assertNotIn("run_ha", chat.query_graph.nodes)
        self.assertNotIn("run_vision", chat.query_graph.nodes)
        self.assertIn("run_ha", chat.agent_graph.nodes)
        model = self.mock_chat()
        payload = {"session_id": "mock", "message": "Ligue a luz", "query_only": False}
        for intent in ("luz", "visao"):
            model.side_effect = [(intent, "mock")]
            response = await self.client.post("chat/query", json=payload)
            self.assertEqual(response.status_code, 200)
            self.assertIn("modo de consulta", response.json()["response"])
            self.assertEqual(response.json()["intent"], intent)
        payload["message"] = "Quanto é sete vezes oito?"
        for path in ("chat", "chat/query"):
            model.side_effect = [("outro", "mock"), ("56", "mock")]
            response = await self.client.post(path, json=payload)
            self.assertEqual(response.json(), {
                "response": "56", "intent": "outro", "session_id": "mock",
                "provider_used": "mock", "history": [],
            })

    async def test_only_full_chat_can_request_a_light_change(self):
        model = self.mock_chat()
        model.side_effect = [
            ("luz", "mock"), ("luz", "mock"),
            ('{"room":"sala","action":"on"}', "mock"), ("Simulado", "mock"),
        ]
        self.enterContext(patch.object(RoomRepository, "get_light_entity", return_value=("light.fake", "light")))
        toggle = self.enterContext(patch(
            "app.services.ha_service.HAService.toggle_light", return_value=(True, "Simulado")
        ))
        payload = {"message": "Ligue a luz da sala"}
        await self.client.post("chat/query", json=payload)
        toggle.assert_not_awaited()
        response = await self.client.post("chat", json=payload)
        self.assertEqual(response.json()["response"], "Simulado")
        toggle.assert_awaited_once_with("light.fake", "light", turn_on=True)

    async def test_missing_camera_stops_before_generation(self):
        model = self.mock_chat()
        model.side_effect = [("visao", "mock"), ("garagem", "mock")]
        response = await self.client.post("chat", json={"message": "Veja a garagem"})
        self.assertIn("não encontrado", response.json()["response"])
        self.assertEqual(model.await_count, 2)
