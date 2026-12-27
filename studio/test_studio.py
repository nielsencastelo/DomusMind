"""Isolated tests use a fresh directory and no user credentials."""

import os, unittest, tempfile, asyncio, json, hashlib
from unittest.mock import patch, AsyncMock, MagicMock
from pathlib import Path
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

dir = tempfile.TemporaryDirectory()
os.environ.update(
    ADMIN_TOKEN="a" * 40,
    VOICE_TOKEN="b" * 40,
    STORAGE_KEY=Fernet.generate_key().decode(),
    DM_HOME=dir.name,
    OLLAMA_URL="http://localhost:11434",
    DOMUS_URL="http://localhost:8000",
    HA_URL="http://localhost:8123",
)
import server as s
from integrations import lambda_function as lam


class Studio(unittest.TestCase):
    def setUp(self):
        s.jobs.clear()
        s.memory.clear()
        s.cfg = s.Config()
        self.ui = TestClient(s.app, headers={"Authorization": "Bearer " + s.ADMIN})
        self.v = TestClient(s.voice, headers={"Authorization": "Bearer " + s.VOICE})
        self.q = dict(action="camera", device="d" * 64)
        self.im = s.jpg(s.np.full((64, 64, 3), 130, dtype=s.np.uint8))

    def test_tokens(self):
        self.assertEqual(TestClient(s.app).get("/settings").status_code, 403)
        self.assertEqual(self.v.get("/settings").status_code, 404)
        self.assertEqual(self.ui.post("/voice", json=self.q).status_code, 404)
        self.assertEqual(self.v.post("/voice", json=self.q).status_code, 403)

    def test_encryption(self):
        r = self.ui.post(
            "/settings", json={"password": "camera-pass", "gemini": "gemini-key"}
        )
        self.assertNotIn("camera-pass", r.text)
        self.assertNotIn("gemini-key", r.text)
        self.assertNotIn(b"camera-pass", s.FILE.read_bytes())
        self.ui.post("/settings", json={"password": ""})
        self.assertEqual(s.cfg.password, "camera-pass")
        self.ui.post("/settings", json={"password": "__DELETE__"})
        self.assertFalse(s.cfg.password)

    def test_validation(self):
        for h in ["8.8.8.8", "127.0.0.1", "169.254.169.254", "url"]:
            self.assertEqual(
                self.ui.post("/settings", json={"host": h}).status_code, 400
            )
        self.assertEqual(
            self.ui.post("/settings", json={"entity": "lock.front"}).status_code, 422
        )

    def test_camera(self):
        s.cfg = s.Config(username="teste", password="a@b", host="192.168.0.100")
        with patch.object(s, "reachable", return_value=True), patch.object(s.cv2, "VideoCapture") as cap:
            cap.return_value.read.return_value = (
                True,
                s.np.zeros((40, 50, 3), s.np.uint8),
            )
            self.assertTrue(self.ui.get("/frame").json()["image"])
            self.assertIn(
                "a%40b@192.168.0.100:554/Streaming/Channels/102", cap.call_args.args[0]
            )
            cap.return_value.read.return_value = (False, None)
            self.assertEqual(self.ui.get("/frame").status_code, 502)

    def test_live_camera(self):
        """Ao vivo como a webcam: uma conexão só, quadros em ordem, e solta a câmera quando ninguém mais vê."""
        s.cfg = s.Config(username="teste", password="a@b", host="192.168.0.100", camera_name="Hikvision")
        self.addCleanup(s.lives.clear)
        with patch.object(s, "reachable", return_value=True), patch.object(s.cv2, "VideoCapture") as cap, patch.object(s, "LIVE_GAP", 0.01), patch.object(s, "LIVE_IDLE", 0.3):
            cam, frame = cap.return_value, (True, s.np.zeros((40, 50, 3), s.np.uint8))
            cam.read.return_value = cam.retrieve.return_value = frame
            cam.grab.side_effect = lambda: s.time.sleep(0.005) or True
            a = self.ui.get("/live").json()
            b = self.ui.get("/live", params=dict(after=a["number"])).json()
            self.assertTrue(b["number"] > a["number"] and b["image"] and b["source"] == "Hikvision")
            self.assertEqual(self.ui.get("/frame").json()["capture_ms"], 0)  # quem precisar de um quadro usa o que já está aberto
            self.assertEqual(cap.call_count, 1)
            s.time.sleep(0.6)
            cam.release.assert_called_once()
            cam.grab.side_effect = lambda: False  # caiu: o pedido seguinte abre de novo, contando do começo
            for _ in range(2):
                self.assertEqual(self.ui.get("/live", params=dict(after=9)).json()["number"], 1)
                s.time.sleep(0.05)
            self.assertEqual(cap.call_count, 3)
            cam.read.return_value = (False, None)
            self.assertEqual(self.ui.get("/live").status_code, 502)
        self.assertEqual(self.ui.get("/live", headers={"Authorization": "Bearer errado"}).status_code, 403)

    def test_cloud_permission(self):
        s.cfg = s.Config(vision="gemini", gemini="mock")
        with patch.object(s, "request", AsyncMock()) as req:
            self.assertEqual(
                self.ui.post(
                    "/ask", json=dict(question="cena", image=self.im)
                ).status_code,
                403,
            )
            req.assert_not_called()

    def test_gemini(self):
        s.cfg = s.Config(vision="gemini", gemini="mock", allow_cloud=True)
        with patch.object(
            s,
            "request",
            AsyncMock(
                return_value={
                    "candidates": [{"content": {"parts": [{"text": "teste"}]}}]
                }
            ),
        ) as req:
            self.assertEqual(
                self.ui.post("/ask", json=dict(question="cena", image=self.im)).json()[
                    "answer"
                ],
                "teste",
            )
            self.assertIn(
                "inline_data", req.call_args.args[1]["contents"][0]["parts"][1]
            )

    def test_ollama(self):
        with patch.object(
            s, "request", AsyncMock(return_value={"message": {"content": "teste"}})
        ) as req:
            self.ui.post("/ask", json=dict(question="azul"))
            self.ui.post("/ask", json=dict(question="cor"))
            self.assertIn("azul", req.call_args.args[1]["messages"][0]["content"])
            self.ui.post("/ask", json=dict(question="cena", image=self.im))
            self.assertTrue(req.call_args.args[1]["messages"][0]["images"])
            self.ui.post("/clear")
            self.assertFalse(s.memory)

    def test_external(self):
        s.cfg = s.Config(entity="switch.escritorio", ha_token="abc")
        with patch.object(
            s, "request", AsyncMock(return_value=dict(state="on", response="ok"))
        ) as req:
            self.assertIn("on", self.ui.get("/status/ha").json()["answer"])
            self.assertEqual(
                self.ui.post("/ask", json=dict(question="oi", core=True)).json()[
                    "answer"
                ],
                "ok",
            )
            self.assertTrue(req.call_args.args[0].endswith("/api/v1/chat"))

    def test_voice_policy(self):
        s.cfg.allow_voice = True
        self.assertEqual(self.v.post("/voice", json=self.q).status_code, 403)
        self.assertEqual(
            self.v.post("/voice", json=dict(self.q, action="toggle")).status_code, 422
        )

    def test_voice_timing(self):
        import time

        s.cfg.allow_voice = s.cfg.allow_camera = True

        async def slow(*a):
            await asyncio.sleep(3.55)
            return "Resposta da câmera"

        with (
            TestClient(s.voice, headers=self.v.headers) as v,
            patch.object(s, "run", slow),
        ):
            self.assertEqual(v.post("/voice", json=self.q).json()["speech"], s.pending)
            time.sleep(0.35)
            self.assertIn(
                "Resposta",
                v.post("/voice", json=dict(self.q, action="result")).json()["speech"],
            )
            self.assertNotIn(
                "Resposta",
                v.post(
                    "/voice", json=dict(self.q, action="result", device="a" * 64)
                ).json()["speech"],
            )

    def test_lambda(self):
        event = {
            "context": {
                "System": {
                    "device": {"deviceId": "echo"},
                    "application": {"applicationId": "skill"},
                }
            },
            "request": {
                "type": "IntentRequest",
                "intent": {
                    "name": "CameraPerguntaIntent",
                    "slots": {"pergunta": {"value": "há caixas"}},
                },
            },
        }
        with (
            patch.dict(
                os.environ,
                dict(
                    SKILL_ID="skill",
                    ALLOWED_DEVICES=hashlib.sha256(b"echo").hexdigest(),
                    CF_ID="id",
                    CF_SECRET="sec",
                    VOICE_URL="https://example.invalid/voice",
                ),
            ),
            patch("urllib.request.build_opener") as mock,
        ):
            mock.return_value.open.return_value.__enter__.return_value.read.return_value = b'{"speech":"OK"}'
            self.assertEqual(
                lam.handler(event, None)["response"]["outputSpeech"]["text"], "OK"
            )
            d = json.loads(mock.return_value.open.call_args.args[0].data)
            self.assertEqual((d["action"], d["question"]), ("camera", "há caixas"))
            event["context"]["System"]["application"]["applicationId"] = "wrong"
            self.assertRaises(PermissionError, lam.handler, event, None)


if __name__ == "__main__":
    unittest.main()
