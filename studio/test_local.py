"""Modo "tudo neste computador": troca, volta das escolhas, voz e escuta locais e nenhuma saída. Modelos de voz simulados."""

import json
import unittest

import numpy as np
from fastapi.testclient import TestClient
from testkit import Net, config, reset, s

import local_voice
from test_speakers import wav

H = {"Authorization": "Bearer " + s.ADMIN}
MINE = dict(text="gemini", vision="gemini", speech="gemini", strict_local=False)


class Fake(local_voice.Local):
    def __init__(self, ready=True):
        super().__init__(".")
        self.ready, self.said, self.heard, self.text = ready, [], [], ("Que horas são?", "pt-BR")

    def hears(self):
        return self.ready

    def warm(self, language):
        pass

    speaks = hears

    def hear(self, sound, names=()):
        self.heard.append(list(names))
        return self.text

    def say(self, sentence, language):
        self.said.append((sentence, language))
        return np.zeros(4, "<i2").tobytes()


class LocalMode(unittest.TestCase):
    def setUp(self):
        self.luz = dict(entity_id="switch.a", name="Luz", room="Escritório", actions=True)
        reset(config(**MINE, gemini="g" * 30, allow_cloud=True, ha_token="h", allow_actions=True, local="qwen3.5:4b", entities=[self.luz]))
        s.contexts.clear()
        s.memory.clear()
        self.net = Net(text="Oi.")
        p = self.net.patch()
        p.start()
        self.addCleanup(p.stop)
        s.own_voice = self.voice = Fake()
        s.MODE_FILE.unlink(missing_ok=True)
        self.addCleanup(s.MODE_FILE.unlink, missing_ok=True)
        self.ui = TestClient(s.app, headers=H)

    def mode(self, local):
        r = self.ui.post("/mode", json=dict(local=local))
        self.net.calls.clear()
        return r

    def hosts(self):
        return {c[0] for c in self.net.calls}

    def test_switch_and_back_keeps_every_choice(self):
        r = self.mode(True).json()
        self.assertEqual(r["mode"], dict(local=True, voice=True))
        self.assertEqual({k: r["config"][k] for k in MINE}, dict(text="ollama", vision="ollama", speech="browser", strict_local=True))
        self.assertTrue(r["saved"]["gemini"])
        self.mode(True)  # repetir não troca o que foi guardado
        r = self.mode(False).json()
        self.assertEqual({k: r["config"][k] for k in MINE}, MINE)
        self.assertEqual(s.cfg.gemini, "g" * 30)
        self.assertEqual(set(json.loads(s.MODE_FILE.read_text())), {"on"})
        self.assertFalse(self.mode(False).json()["mode"]["local"])

    def test_nothing_leaves_and_everything_answers(self):
        self.mode(True)
        self.assertEqual(self.ui.post("/listen", json=dict(audio=wav())).json(), dict(text="Que horas são?", language="pt-BR"))
        self.assertEqual(self.voice.heard[0][:2], ["Luz", "Escritório"])
        self.assertIn("Webcam", self.voice.heard[0])  # as câmeras também ajudam a grafia
        r = self.ui.post("/speak", json=dict(text="Oi. **Tudo bem?** 😀 https://a.com", language="es-ES"))
        self.assertEqual((r.content, self.voice.said), (b"\0" * 16, [("Oi.", "es-ES"), ("Tudo bem?", "es-ES")]))
        self.assertEqual(self.ui.post("/ask", json=dict(question="Por que o céu é azul?", talk=True, chat=True)).json()["answer"], "Oi.")
        self.assertEqual(self.ui.post("/ask", json=dict(question="Certo, liga a luz", talk=True, chat=True)).json()["answer"], "Pronto, liguei a luz.")
        d = self.ui.post("/ask", json=dict(question="Pesquise na internet as notícias", talk=True, chat=True)).json()
        self.assertIn("modo local", d["answer"])
        self.assertEqual(self.hosts(), {"localhost"})

    def test_missing_pieces_are_explained_and_never_use_the_cloud(self):
        s.own_voice = Fake(ready=False)
        self.assertEqual(self.mode(True).json()["mode"], dict(local=True, voice=False))
        d = self.ui.get("/mode").json()
        self.assertEqual((d["model"], d["sees"], d["hears"], d["speaks"]), (True, True, False, False))
        self.assertIn("-Local", d["install"])
        for route, body in (("/listen", dict(audio=wav())), ("/speak", dict(text="oi"))):
            self.assertEqual(self.ui.post(route, json=body).status_code, 409)
        self.assertEqual(self.hosts(), {"localhost"})
        self.mode(False)
        self.net.missing = ("qwen3.5:4b", "gemma3:4b")  # sobra só um modelo que não vê
        r = self.ui.post("/mode", json=dict(local=True))
        self.assertEqual((r.status_code, s.cfg.text), (409, "gemini"))
        self.net.ollama_down = True
        self.assertIn("Ollama não respondeu", self.ui.post("/mode", json=dict(local=True)).json()["detail"])

    def test_picks_an_installed_model(self):
        s.cfg = s.cfg.model_copy(update=dict(local="nao-instalado:1b"))
        self.assertEqual(self.ui.get("/mode").json()["model_name"], "qwen3.5:4b")
        self.assertEqual(self.mode(True).json()["config"]["local"], "qwen3.5:4b")

    def test_choosing_the_cloud_by_hand_leaves_the_mode(self):
        c = self.mode(True).json()["config"]
        r = self.ui.post("/settings", json={**c, "strict_local": False, "text": "gemini"}).json()
        self.assertFalse(r["mode"]["local"])
        self.assertEqual(self.mode(False).json()["config"]["text"], "gemini")
        s.MODE_FILE.write_text("{")
        self.assertFalse(self.ui.get("/settings").json()["mode"]["local"])

    def test_local_model_reads_requests_only_when_it_may_be_one(self):
        self.mode(True)
        chats = lambda q: len([c for c in (self.net.calls.clear(), self.ui.post("/ask", json=dict(question=q, talk=True, chat=True)), self.net.paths("/api/chat"))[2]])
        self.assertEqual(chats("Por que o céu é azul?"), 1)
        self.net.text = json.dumps(dict(action="on", devices=[1], explicit=True, more=False))
        self.assertEqual(chats("tá escuro no escritório, dá um jeito"), 1)  # leu o pedido e não gastou outra resposta
        self.assertEqual(self.net.states, {"switch.a": "on"})

    def test_sentences(self):
        self.assertEqual(local_voice.sentences("Oi! Tudo bem? **Sim**."), ["Oi!", "Tudo bem?", "Sim."])
        long = local_voice.sentences("palavra, " * 80)
        self.assertTrue(all(len(p) <= 221 for p in long) and len(long) > 2)
        self.assertEqual(local_voice.sentences("😀 https://a.com ***"), [])

    def test_only_the_panel(self):
        for method in ("GET", "POST"):
            self.assertEqual(TestClient(s.app).request(method, "/mode", json=dict(local=True)).status_code, 403)
            self.assertEqual(TestClient(s.voice, headers=H).request(method, "/mode", json=dict(local=True)).status_code, 404)


if __name__ == "__main__":
    unittest.main()
