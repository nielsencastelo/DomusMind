import asyncio
import unittest

import cv2
import httpx
import numpy as np

from sources import Sources


class SourceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.fixture = Sources()
        base = self.enterContext(self.fixture.serve())
        self.http = await self.enterAsyncContext(httpx.AsyncClient(base_url=base, trust_env=False))

    async def test_delay_duplicates_revision_and_recovery(self):
        path = "/api/events"
        self.fixture.emit({"id": "demo", "label": "cat"}, copies=2)
        self.fixture.emit({"id": "demo", "label": "dog"})
        self.fixture.delay[path] = .25
        with self.assertRaises(httpx.ReadTimeout):
            await self.http.get(path, timeout=.05)
        self.fixture.delay.clear()
        self.fixture.offline.add(path)
        self.assertEqual((await self.http.get(path)).status_code, 503)
        self.fixture.offline.clear()
        events = (await self.http.get(path)).json()
        self.assertEqual([e["label"] for e in events], ["cat", "cat", "dog"])

    async def test_camera_and_model(self):
        frame, model = await asyncio.gather(
            self.http.get("/camera.jpg"), self.http.post("/api/chat", json={"model": "demo"})
        )
        image = cv2.imdecode(np.frombuffer(frame.content, np.uint8), cv2.IMREAD_COLOR)
        self.assertEqual(image.shape, (180, 320, 3))
        self.assertEqual(model.json()["message"]["content"], self.fixture.sentence)
        self.assertFalse(self.fixture.writes)

    async def test_read_only_ha_counts_attempts(self):
        path = "/api/services/light/turn_on"
        self.assertEqual((await self.http.post(path)).status_code, 403)
        self.assertEqual(self.fixture.writes, [path])
        self.assertEqual((await self.http.get("/api/states/light.demo")).json()["state"], "off")
        self.assertEqual((await self.http.get("/api/v1/events")).status_code, 404)
