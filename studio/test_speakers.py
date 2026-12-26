"""Vozes: cadastro, identificação, privacidade e limites. Motor simulado: cada tom de som é uma pessoa."""

import base64
import io
import json
import unittest
import wave
from unittest.mock import patch

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from testkit import Net, config, reset, s

import faces
import speakers
from test_faces import ANA as ANA_FACE, Fake as FakeFaces, H, picture

np = s.np
ANA, BIA, CAIO = 200, 700, 1500


def wav(tone=ANA, seconds=4.0, volume=0.3, rate=speakers.RATE):
    sound = volume * np.sin(2 * np.pi * tone * np.arange(int(seconds * rate)) / rate)
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(rate)
        f.writeframes((np.clip(sound, -1, 1) * 32767).astype(np.int16).tobytes())
    return base64.b64encode(out.getvalue()).decode()


class Fake(speakers.Engine):
    def __init__(self):
        self.ready, self.calls, self.queue = True, 0, []

    def available(self):
        return self.ready

    def vector(self, talk):
        self.calls += 1
        if self.queue:
            return self.queue.pop(0)
        tone = np.argmax(np.abs(np.fft.rfft(talk[:16000])))
        v = np.zeros(192)
        v[int(tone) // 100] = 1
        return v


class Speakers(unittest.TestCase):
    def setUp(self):
        reset(config(text="gemini", vision="gemini", gemini="g" * 30, allow_cloud=True, speech="gemini"))
        self.net = Net(text="Oi.")
        p = self.net.patch()
        p.start()
        self.addCleanup(p.stop)
        path = s.DATA / "speakers.bin"
        path.unlink(missing_ok=True)
        self.engine = Fake()
        s.voices = speakers.Book(path, s.vault, self.engine)
        s.book = faces.Book(s.DATA / "faces.bin", s.vault, FakeFaces())
        self.addCleanup(path.unlink, missing_ok=True)
        self.addCleanup((s.DATA / "faces.bin").unlink, missing_ok=True)
        self.ui = TestClient(s.app, headers=H(s.ADMIN))

    def on(self, **k):
        self.assertEqual(self.ui.post("/speakers/settings", json=dict(enabled=True, **k)).status_code, 200)

    def enroll(self, name="Ana", tone=ANA, **k):
        return self.ui.post("/speakers/people", json={**dict(name=name, audios=[wav(tone)] * 3, consent=True), **k})

    def talk(self, question, tone=ANA, seconds=3.0, **k):
        """Como o painel: ouve e depois pergunta."""
        heard = self.ui.post("/listen", json=dict(audio=wav(tone, seconds))).json()
        self.net.calls.clear()
        return self.ui.post("/ask", json=dict(
            question=question, talk=True, heard=heard.get("heard", ""), speaker=heard.get("person", {}).get("id", ""), trust=heard.get("trust", ""), **k)).json()

    def sent(self):
        return json.dumps([c[2] for c in self.net.calls], ensure_ascii=False)

    def test_off_by_default_changes_nothing(self):
        self.assertFalse(self.ui.get("/speakers").json()["enabled"])
        for r in (self.enroll(), self.ui.post("/speakers/identify", json=dict(audio=wav()))):
            self.assertEqual((r.status_code, r.json()["code"]), (409, "disabled"))
        self.assertEqual(self.ui.post("/listen", json=dict(audio=wav())).json(), {"text": "Oi.", "language": "pt-BR"})
        self.assertEqual(self.talk("Quem está falando?")["answer"], "Oi.")  # segue para o modelo, como antes
        self.assertEqual(self.engine.calls, 0)
        self.assertFalse((s.DATA / "speakers.bin").exists())

    def test_only_the_panel_reaches_voices(self):
        for route in ("/speakers", "/speakers/people", "/speakers/identify"):
            for token in (s.VOICE, s.ASSIST, s.ADMIN):
                self.assertEqual(TestClient(s.voice, headers=H(token)).post(route, json={}).status_code, 404)
            self.assertEqual(TestClient(s.app, headers=H(s.VOICE)).post(route, json={}).status_code in (403, 405), True)
        self.assertEqual(TestClient(s.app).get("/speakers").status_code, 403)

    def test_enroll_needs_consent_and_stays_home(self):
        self.on()
        for bad in (dict(consent=False), dict(audios=[wav()] * 2), dict(name="Ana <b>")):
            self.assertEqual(self.enroll(**bad).status_code, 422)
        d = self.enroll().json()
        self.assertEqual([(p["name"], p["samples"]) for p in d["people"]], [("Ana", 3)])
        self.assertNotIn("vectors", json.dumps(d))
        self.enroll("Bia", BIA)
        for tone, heard, name in ((ANA, "ok", "Ana"), (BIA, "ok", "Bia"), (CAIO, "unknown", None)):
            r = self.ui.post("/speakers/identify", json=dict(audio=wav(tone))).json()
            self.assertEqual((r["heard"], r["person"] and r["person"]["name"]), (heard, name))
        self.assertEqual(self.net.calls, [])  # nada saiu do computador
        raw = (s.DATA / "speakers.bin").read_bytes()
        self.assertNotIn(b'"Ana"', raw)
        self.assertEqual(set(json.loads(s.vault.decrypt(raw))["people"][0]),
                         {"id", "name", "model", "vectors", "consent_at", "created_at", "updated_at"})
        self.assertLess(len(raw), 60000)  # assinaturas, não gravações

    def test_bad_recordings_are_explained(self):
        self.on()
        silence = wav(volume=0.0)
        for audio, code in ((silence, "too_short"), (wav(seconds=1), "too_short"), (wav(volume=0.008), "too_quiet"), (wav(volume=3), "too_loud")):
            self.assertEqual(self.ui.post("/speakers/check", json=dict(audio=audio)).json()["code"], code)
        for audio in ("x" * 200, base64.b64encode(b"RIFF" + b"\0" * 100).decode(), wav(rate=8000)):
            self.assertEqual(self.ui.post("/speakers/check", json=dict(audio=audio)).json()["code"], "bad_audio")
        self.assertEqual(self.enroll(audios=[wav(), wav(), wav(BIA)]).json()["code"], "samples_differ")
        self.enroll()
        self.assertEqual(self.enroll("Outra").json()["code"], "already_enrolled")
        self.assertEqual(self.enroll("ANÁ", BIA).json()["code"], "name_taken")
        self.assertEqual(self.ui.post("/speakers/identify", json=dict(audio=silence)).json(), dict(heard="short", person=None))

    def test_doubt_is_unknown(self):
        self.on()
        self.enroll()
        self.enroll("Bia", BIA)
        both = np.zeros(192)
        both[[2, 7]] = 2**-0.5
        weak = np.zeros(192)
        weak[[2, 50]] = 0.59, (1 - 0.59**2) ** 0.5
        for vector in (both, weak):
            self.engine.queue = [vector]
            self.assertEqual(self.ui.post("/speakers/identify", json=dict(audio=wav())).json()["heard"], "unknown")

    def test_who_is_talking_never_uses_the_model(self):
        self.on()
        self.enroll()
        d = self.talk("Domus, quem está falando?")
        self.assertEqual((d["answer"], d["person"]["name"], d["provider"], d["private"]), ("Pela voz, parece ser Ana.", "Ana", "local", True))
        self.assertEqual(self.talk("Quem sou eu?")["answer"], "Pela voz, parece ser Ana.")
        self.assertIn("Não reconheço", self.talk("Quem está falando?", CAIO)["answer"])
        self.assertIn("pouca fala", self.talk("Quem está falando?", seconds=0.6)["answer"])
        self.assertIn("Pergunte falando", self.ui.post("/ask", json=dict(question="Quem está falando?")).json()["answer"])
        self.assertEqual(self.net.calls, [])
        self.assertFalse(s.memory)

    def test_name_goes_to_gemini_only_with_permission(self):
        self.on()
        self.enroll("Zuleica")
        d = self.talk("Oi")
        self.assertEqual(d["person"]["name"], "Zuleica")  # o painel sabe
        self.assertNotIn("private", d)  # a resposta não cita o nome: a voz do Gemini pode falar
        self.assertNotIn("Zuleica", self.sent())
        self.net.text = "Olá, Zuleica!"
        self.assertTrue(self.talk("Oi")["private"])
        self.on(cloud_name=True)
        d = self.talk("Oi")
        self.assertIn("Zuleica", self.sent())
        self.assertIn("pela voz", self.sent())
        self.assertNotIn("private", d)

    def test_face_and_voice_that_disagree_name_nobody(self):
        self.on(cloud_name=True)
        self.enroll("Bia", ANA)
        self.ui.post("/faces/settings", json=dict(enabled=True, cloud_name=True))
        self.ui.post("/faces/people", json=dict(name="Zuleica", images=[picture(ANA_FACE)] * 3, consent=True))
        d = self.talk("Oi", image=picture(ANA_FACE))
        self.assertNotIn("person", d)
        self.assertNotIn("Zuleica", self.sent())
        self.assertNotIn("Bia", self.sent())

    def test_voice_gives_no_permission(self):
        self.on()
        self.enroll()
        s.cfg = config(speech="gemini", gemini="g" * 30, entities=[dict(entity_id="input_boolean.luz", name="Luz", actions=True)])
        self.assertIn("desativado", self.talk("ligue a luz")["answer"])
        self.assertEqual(self.net.paths("/api/services"), [])
        r = self.ui.post("/ask", json=dict(question="Quem está falando?", heard="ok", speaker="p-" + "0" * 12)).json()
        self.assertNotIn("person", r)

    def test_only_a_registered_voice_gives_orders(self):
        self.on(cloud_name=True)
        ana = self.enroll().json()["people"][0]
        entities = [dict(entity_id="light.a", name="Luz", actions=True)]
        s.cfg = config(text="gemini", vision="gemini", allow_cloud=True, speech="gemini", gemini="g" * 30, ha_token="h", allow_actions=True, entities=entities)
        self.net.states.clear()
        # Sem voz conhecida: conversa, mas nenhum pedido chega a aparelhos, câmera, rotina, memória ou internet.
        for order in ("Ligue a luz", "A luz está ligada?", "Pesquisa na internet o preço do dólar", "cadastre minha voz"):
            d = self.talk(order, tone=BIA, chat=True, image=picture(ANA_FACE))
            self.assertIn("só faço para Ana", d["answer"], order)
            self.assertNotIn("action", d)
            self.assertEqual(self.net.calls, [], order)
        for order in ("me lembra às oito de tomar remédio", "lembra que eu gosto de café", "o que você está vendo?", "Por que o céu é azul?"):
            self.assertEqual(self.talk(order, tone=BIA, chat=True, image=picture(ANA_FACE))["answer"], "Oi.")
            self.assertEqual(len(self.net.calls), 1, order)
            sent = self.sent()
            self.assertIn("NÃO foi reconhecida", sent)
            for hidden in ("inline_data", "google_search", "Luz", "responseSchema"):
                self.assertNotIn(hidden, sent, order)
        self.net.text = "Paris."
        self.talk("Qual é a capital da França?", chat=True)
        self.talk("E da Espanha?", tone=BIA, chat=True)
        self.assertNotIn("Paris", self.sent())  # nem o que a casa conversou chega ao estranho
        s.contexts.clear()
        self.net.text = "Pronto, liguei a luz."  # nem que o modelo afirme
        self.assertIn("só faço para Ana", self.talk("dá uma claridade aí", tone=BIA, chat=True)["answer"])
        self.net.text = "Oi."
        self.assertEqual((self.net.states, s.plans.data.routines), ({}, []))
        self.assertIn("frase um pouco maior", self.talk("Ligue a luz", tone=ANA, seconds=0.4, chat=True)["answer"])  # curta demais, sem ninguém confirmado
        self.assertIn("liguei", self.talk("Ligue a luz", chat=True)["answer"])
        self.assertIn("desliguei", self.talk("Desligue a luz", seconds=0.4, chat=True)["answer"])  # logo depois da voz certa, um pedido curto vale
        self.assertIn("só faço para Ana", self.talk("Ligue a luz", tone=BIA, chat=True)["answer"])  # e um estranho, nem assim
        self.assertEqual(self.net.states, {"light.a": "off"})
        typed = lambda: self.ui.post("/ask", json=dict(question="Ligue a luz", chat=True)).json()["answer"]
        self.assertIn("liguei", typed())  # digitado no painel: quem digita já entrou com o código
        self.assertEqual(self.ui.post("/speakers/guard", json=dict(enabled=False)).json(), dict(enabled=False, active=False))
        self.assertIn("desliguei", self.talk("Desligue a luz", tone=BIA, chat=True)["answer"])
        self.ui.post("/speakers/guard", json=dict(enabled=True))
        self.ui.delete("/speakers/people/" + ana["id"])
        self.assertIn("liguei", self.talk("Ligue a luz", tone=BIA, chat=True)["answer"])  # ninguém cadastrado: não há de quem ser

    def test_failure_does_not_block_the_conversation(self):
        self.on()
        self.enroll()
        with patch.object(self.engine, "vector", side_effect=RuntimeError("x")):
            self.assertEqual(self.ui.post("/listen", json=dict(audio=wav())).json(), {"text": "Oi.", "language": "pt-BR"})
        fake = base64.b64encode(b"RIFF" + b"\0" * 100).decode()
        self.assertEqual(self.ui.post("/listen", json=dict(audio=fake)).json(), {"text": "Oi.", "language": "pt-BR"})
        self.engine.ready = False
        self.assertEqual(self.ui.post("/speakers/settings", json=dict(enabled=True)).status_code, 503)

    def test_delete_and_wrong_key(self):
        self.on(cloud_name=True)
        ana = self.enroll().json()["people"][0]
        self.talk("Oi")
        self.assertTrue(s.memory)
        self.assertEqual(self.ui.post("/speakers/people/" + ana["id"], json=dict(name="Aninha")).json()["people"][0]["name"], "Aninha")
        self.assertEqual(self.ui.delete("/speakers/people/" + ana["id"]).json()["people"], [])
        self.assertFalse(s.memory)
        self.assertNotIn("person", self.talk("Oi"))
        self.enroll()
        path = s.DATA / "speakers.bin"
        raw = path.read_bytes()
        s.voices = speakers.Book(path, Fernet(Fernet.generate_key()), self.engine)
        self.assertEqual({k: self.ui.get("/speakers").json()[k] for k in ("broken", "enabled", "people")}, dict(broken=True, enabled=False, people=[]))
        self.assertIn("vozes", self.ui.post("/speakers/settings", json=dict(enabled=True)).json()["detail"])
        self.assertEqual(path.read_bytes(), raw)
        self.assertFalse(self.ui.delete("/speakers").json()["broken"])
        self.assertFalse(path.exists())

    def test_report_and_logs_have_no_people(self):
        self.on()
        with self.assertLogs("domus", "INFO") as logs:
            s.log.info("início")
            self.enroll("Zuleica")
            self.talk("Quem está falando?")
        self.assertNotIn("Zuleica", "\n".join(logs.output) + self.ui.get("/diagnostics/report").text)

    def test_phrases(self):
        cases = {
            "who": ["Quem está falando?", "Domus, quem está falando com você agora?", "Você reconhece minha voz?", "De quem é essa voz?",
                    "Who is speaking?", "Do you recognize my voice?", "¿Quién está hablando?", "¿Reconoces mi voz?"],
            "enroll": ["Cadastre minha voz", "Domus, quero cadastrar a minha voz", "Register my voice", "Registra mi voz"],
            "forget": ["Esqueça minha voz", "Forget my voice", "Borra mi voz"],
            None: ["Não cadastre minha voz", "Quem está falando na televisão?", "Grave a voz do cantor", "Como cadastrar minha voz?",
                   "Abaixe a voz", "ligue a luz", "Quem fala português?"],
        }
        for kind, phrases in cases.items():
            for p in phrases:
                self.assertEqual(speakers.intent(p), kind, p)
        for p in cases["enroll"] + cases["forget"]:
            self.assertIsNone(faces.intent(p), p)
        for language, say in speakers.SAY.items():
            self.assertEqual(set(say), set(speakers.SAY["pt-BR"]), language)
        self.assertEqual(self.ui.post("/ask", json=dict(question="Cadastre minha voz")).json()["action"], "open_voices")

    def test_features_do_not_depend_on_volume(self):
        sound = np.random.default_rng(1).standard_normal(16000).astype(np.float32) * 0.1
        a = speakers.features(sound)
        self.assertEqual(a.shape, (98, 80))
        self.assertLess(float(np.abs(a - speakers.features(sound * 0.5)).max()), 1e-3)


if __name__ == "__main__":
    unittest.main()
