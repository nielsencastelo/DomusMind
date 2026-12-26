"""Contagem do uso do Gemini: tipos, totais, privacidade e falhas. Rede simulada."""

import base64
import json
import unittest

import httpx
from fastapi.testclient import TestClient
from testkit import Net, config, reset, s

import usage
from test_speakers import wav

H = {"Authorization": "Bearer " + s.ADMIN}


class Usage(unittest.TestCase):
    def setUp(self):
        reset(config(text="gemini", vision="gemini", gemini="g" * 30, allow_cloud=True, speech="gemini", ha_token="h", allow_actions=True,
                     entities=[dict(entity_id="switch.a", name="Luz", actions=True)]))
        s.contexts.clear()
        self.net = Net()
        self.net.gemini = self.gemini
        p = self.net.patch()
        p.start()
        self.addCleanup(p.stop)
        self.path = s.DATA / "usage.json"
        self.path.unlink(missing_ok=True)
        s.meter = usage.Meter(self.path)
        self.addCleanup(self.path.unlink, missing_ok=True)
        self.ui = TestClient(s.app, headers=H)

    def gemini(self, body):
        used = dict(promptTokenCount=100, candidatesTokenCount=10, thoughtsTokenCount=5)
        if usage.kind(body) == "speech":
            piece = {"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(b"\0\0" * 9).decode()}}]}}], "usageMetadata": used}
            return httpx.Response(200, text="data: " + json.dumps(piece) + "\n\n")
        return httpx.Response(200, json={"usageMetadata": used, "candidates": [{
            "content": {"parts": [{"text": "segredo da resposta"}]}, "groundingMetadata": {"webSearchQueries": ["a", "b"]} if usage.kind(body) == "text" else {}}]})

    def test_counts_by_kind_without_content(self):
        self.ui.post("/ask", json=dict(question="segredo da pergunta", talk=True, chat=True))
        self.ui.post("/ask", json=dict(question="e agora?", talk=True, chat=True, image=s.synthetic()))
        self.ui.post("/listen", json=dict(audio=wav()))
        self.ui.post("/speak", json=dict(text="oi"))
        d = self.ui.get("/usage").json()["today"]
        self.assertEqual({k: v["calls"] for k, v in d["kinds"].items()}, dict(text=1, image=1, request=2, listen=1, speech=1))
        self.assertEqual((d["kinds"]["text"]["input"], d["kinds"]["text"]["output"], d["searches"]), (100, 15, 2))
        self.assertNotIn("segredo", self.path.read_text("utf8"))
        self.assertEqual(usage.Meter(self.path).summary(), s.meter.summary())

    def test_month_limit_and_bad_file(self):
        for d in range(1, 29):
            s.meter.add("text", {}, f"2026-11-{d:02}")
        for d in range(1, 11):
            s.meter.add("text", {}, f"2026-12-{d:02}")
        self.assertEqual(len(s.meter.days), usage.DAYS)
        found = s.meter.summary("2026-12-10")
        self.assertEqual((found["today"]["kinds"]["text"]["calls"], found["month"]["kinds"]["text"]["calls"]), (1, 10))
        for bad in ("", "[]", "{", '{"2026-12-10": 3}'):
            self.path.write_text(bad)
            usage.Meter(self.path).add("text", {"usageMetadata": None, "candidates": None})

    def test_only_the_panel_and_local_is_free(self):
        self.assertEqual(TestClient(s.app).get("/usage").status_code, 403)
        self.assertEqual(TestClient(s.voice, headers=H).get("/usage").status_code, 404)
        reset(config())
        self.net.text = "Oi."
        self.ui.post("/ask", json=dict(question="oi", talk=True, chat=True))
        self.assertEqual(self.ui.get("/usage").json()["today"]["kinds"]["text"]["calls"], 0)


if __name__ == "__main__":
    unittest.main()
