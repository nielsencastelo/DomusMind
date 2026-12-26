"""Rostos: cadastro, identificação, privacidade e reversão. Motor simulado: cada cor de foto é um rosto."""

import json
import unittest
from unittest.mock import patch

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from testkit import Net, config, reset, s

import faces

np = s.np
H = lambda t: {"Authorization": "Bearer " + t}
ANA, BIA, CAIO = 40, 120, 200


def picture(tone):
    return s.jpg(np.full((120, 120, 3), tone, np.uint8))


def vec(tone, twist=0.0):
    v = np.zeros(128)
    v[{0: 0, 1: 1, 2: 2}[min(2, tone // 80)]] = 1
    v[50] = twist
    return v / np.linalg.norm(v)


def face(vector, size=100, **k):
    return {**dict(box=[10, 10, size, size], sharp=90.0, light=120.0, vector=vector), **k}


class Fake(faces.Engine):
    """Sem modelos: o rosto vem do tom da foto, ou de `queue` quando o teste escolhe."""

    def __init__(self):
        self.queue, self.calls, self.ready = [], 0, True

    def available(self):
        return self.ready

    def faces(self, frame):
        self.calls += 1
        return self.queue.pop(0) if self.queue else [face(vec(int(frame.mean())))]


class Faces(unittest.TestCase):
    def setUp(self):
        reset(config(text="gemini", vision="gemini", gemini="g" * 30, allow_cloud=True))
        self.net = Net(text="Oi.")
        p = self.net.patch()
        p.start()
        self.addCleanup(p.stop)
        path = s.DATA / "faces.bin"
        path.unlink(missing_ok=True)
        self.engine = Fake()
        s.book = faces.Book(path, s.vault, self.engine)
        self.addCleanup(path.unlink, missing_ok=True)
        self.ui = TestClient(s.app, headers=H(s.ADMIN))

    def on(self, **k):
        r = self.ui.post("/faces/settings", json=dict(enabled=True, **k))
        self.assertEqual(r.status_code, 200)

    def enroll(self, name="Ana", tone=ANA, **k):
        return self.ui.post("/faces/people", json={**dict(name=name, images=[picture(tone)] * 3, consent=True), **k})

    def ask(self, question, tone=None, **k):
        return self.ui.post("/ask", json=dict(question=question, image=picture(tone) if tone else "", **k)).json()

    def sent(self):
        return json.dumps([c[2] for c in self.net.calls], ensure_ascii=False)

    def test_off_by_default_changes_nothing(self):
        self.assertFalse(self.ui.get("/faces").json()["enabled"])
        for r in (self.enroll(), self.ui.post("/faces/identify", json=dict(image=picture(ANA)))):
            self.assertEqual((r.status_code, r.json()["code"]), (409, "disabled"))
        d = self.ask("Quem sou eu?", ANA)
        self.assertEqual(d["answer"], "Oi.")  # seguiu para o modelo, como antes
        self.assertNotIn("person", d)
        self.assertEqual(self.engine.calls, 0)
        self.assertFalse((s.DATA / "faces.bin").exists())

    def test_only_the_panel_reaches_faces(self):
        for route in ("/faces", "/faces/people", "/faces/identify"):
            self.assertEqual(TestClient(s.app).get(route).status_code in (403, 405), True)
            for token in (s.VOICE, s.ASSIST, s.ADMIN):
                self.assertEqual(TestClient(s.voice, headers=H(token)).post(route, json={}).status_code, 404)
        self.assertEqual(TestClient(s.app, headers=H(s.VOICE)).get("/faces").status_code, 403)
        self.assertEqual(TestClient(s.app, headers=H(s.VOICE)).delete("/faces").status_code, 403)

    def test_enroll_needs_consent_and_identifies(self):
        self.on()
        for bad in (dict(consent=False), dict(images=[picture(ANA)] * 2), dict(name="Ana <b>")):
            self.assertEqual(self.enroll(**bad).status_code, 422)
        self.assertEqual(self.ui.get("/faces").json()["people"], [])
        d = self.enroll().json()
        self.assertEqual([(p["name"], p["samples"]) for p in d["people"]], [("Ana", 3)])
        self.assertNotIn("vectors", json.dumps(d))
        self.enroll("Bia", BIA)
        for tone, name in ((ANA, "Ana"), (BIA, "Bia"), (CAIO, None)):
            f = self.ui.post("/faces/identify", json=dict(image=picture(tone))).json()["faces"]
            self.assertEqual([x["person"] and x["person"]["name"] for x in f], [name])
            self.assertEqual(f[0]["box"], [83, 83, 833, 833])
        self.assertEqual(self.net.calls, [])  # nada saiu do computador

    def test_file_is_encrypted_without_photos_and_survives_restart(self):
        self.on()
        self.enroll()
        path = s.DATA / "faces.bin"
        raw = path.read_bytes()
        self.assertNotIn(b'"Ana"', raw)
        self.assertLess(len(raw), 20000)
        self.assertEqual(set(json.loads(s.vault.decrypt(raw))["people"][0]),
                         {"id", "name", "model", "vectors", "consent_at", "created_at", "updated_at"})
        self.assertEqual(faces.Book(path, s.vault, self.engine).data, s.book.data)
        self.assertNotIn("faces", s.cfg.model_dump())  # a 1.1.0 ainda abre settings.bin

    def test_wrong_key_keeps_file_and_studio_opens(self):
        self.on()
        self.enroll()
        path = s.DATA / "faces.bin"
        raw = path.read_bytes()
        s.book = faces.Book(path, Fernet(Fernet.generate_key()), self.engine)
        d = self.ui.get("/faces").json()
        self.assertEqual((d["broken"], d["enabled"], d["people"]), (True, False, []))
        self.assertEqual(self.ui.post("/faces/settings", json=dict(enabled=True)).json()["code"], "store_broken")
        self.assertEqual(path.read_bytes(), raw)
        self.assertFalse(self.ui.delete("/faces").json()["broken"])
        self.assertFalse(path.exists())

    def test_bad_photos_are_explained(self):
        self.on()
        good = vec(ANA)
        cases = dict(no_face=[], many_faces=[face(good), face(good)], too_small=[face(good, 40)],
                     bad_light=[face(good, light=10.0)], blurry=[face(good, sharp=3.0)])
        for code, found in cases.items():
            self.engine.queue = [found]
            self.assertEqual(self.ui.post("/faces/check", json=dict(image=picture(ANA))).json()["code"], code)
            self.engine.queue = [[face(good)], found]
            self.assertEqual(self.enroll().json()["code"], code)
        self.engine.queue = [[face(good)], [face(vec(BIA))]]
        self.assertEqual(self.enroll().json()["code"], "samples_differ")
        self.assertEqual(self.ui.post("/faces/check", json=dict(image="x" * 200)).status_code, 400)
        self.assertEqual(s.book.data.people, [])

    def test_no_duplicates_and_redo(self):
        self.on()
        ana = self.enroll().json()["people"][0]
        self.assertEqual(self.enroll("Outra").json()["code"], "already_enrolled")
        self.assertEqual(self.enroll("ANÁ", BIA).json()["code"], "name_taken")
        self.assertEqual(self.enroll(person_id="p-" + "0" * 12).json()["code"], "not_found")
        d = self.enroll(tone=CAIO, person_id=ana["id"]).json()["people"]
        self.assertEqual([p["id"] for p in d], [ana["id"]])
        self.assertIsNone(s.book.match(vec(ANA)))  # as fotos antigas deixam de valer
        self.assertEqual(self.ui.post("/faces/people/" + ana["id"], json=dict(name="Aninha")).json()["people"][0]["name"], "Aninha")

    def test_doubt_is_unknown(self):
        self.on()
        self.enroll()
        self.enroll("Bia", BIA)
        near = vec(ANA) + vec(BIA)
        self.assertIsNone(s.book.match(near / np.linalg.norm(near)))
        weak = vec(ANA, 3.0)
        self.assertLess(float(weak @ vec(ANA)), faces.THRESHOLD)
        self.assertIsNone(s.book.match(weak))
        self.engine.queue = [[face(vec(ANA)), face(vec(ANA), 50)]]
        found = self.ui.post("/faces/identify", json=dict(image=picture(ANA))).json()["faces"]
        self.assertEqual([bool(f["person"]) for f in found], [True, False])

    def test_delete_forgets_everywhere(self):
        self.on(cloud_name=True)
        ana = self.enroll().json()["people"][0]
        self.ask("Oi", ANA, talk=True)
        self.assertTrue(s.memory)
        self.assertEqual(self.ui.delete("/faces/people/" + ana["id"]).json()["people"], [])
        self.assertFalse(s.memory)
        self.assertNotIn("Ana", s.vault.decrypt((s.DATA / "faces.bin").read_bytes()).decode())
        self.assertNotIn("person", self.ask("Oi", ANA))

    def test_who_am_i_never_uses_the_model(self):
        self.on()
        self.assertIn("Preciso ver você", self.ask("Quem sou eu?")["answer"])
        self.assertIn("ainda não conheço", self.ask("Quem sou eu?", ANA)["answer"])
        self.enroll()
        d = self.ask("Domus, você sabe quem eu sou?", ANA, talk=True)
        self.assertEqual((d["answer"], d["person"]["name"], d["provider"]), ("Você parece ser Ana.", "Ana", "local"))
        self.engine.queue = [[face(vec(ANA)), face(vec(BIA)), face(vec(CAIO))]]
        self.assertEqual(self.ask("Quem está aí?", ANA)["answer"], "Parece ser Ana. Também vejo 2 pessoas que não conheço.")
        self.engine.queue = [[face(vec(ANA)), face(vec(BIA))]]
        d = self.ask("Quem sou eu?", ANA)
        self.assertIn("mais de uma pessoa", d["answer"])
        self.assertNotIn("person", d)
        self.assertEqual(self.net.calls, [])
        self.assertFalse(s.memory)

    def test_name_goes_to_gemini_only_with_permission(self):
        self.on()
        self.enroll("Zuleica")
        self.assertEqual(self.ask("Oi", ANA, talk=True)["person"]["name"], "Zuleica")  # o painel sabe
        self.assertNotIn("Zuleica", self.sent())
        self.on(cloud_name=True)
        self.ask("Oi", ANA, talk=True)
        self.assertIn("Zuleica", self.sent())

    def test_name_stays_when_any_model_is_remote(self):
        self.on()
        self.enroll("Zuleica")
        for change, told in ((dict(), True), (dict(text="gemini"), False), (dict(local="x:cloud"), False)):
            s.cfg = config(**{**dict(gemini="g" * 30, allow_cloud=True), **change})
            self.net.calls.clear()
            s.infos.clear()
            self.ask("Oi", ANA)
            self.assertEqual("Zuleica" in self.sent(), told, change)

    def test_several_people_are_named_by_place(self):
        self.on(cloud_name=True)
        self.enroll()
        two = [face(vec(ANA)), dict(face(vec(CAIO), 90), box=[90, 10, 25, 25])]
        two[0]["box"] = [5, 10, 30, 30]
        self.engine.queue = [two]
        self.ask("Quem é ela?", ANA, talk=True)
        self.assertIn("Ana na metade esquerda da imagem; uma pessoa que não está cadastrada na metade direita", self.sent())
        self.on(cloud_name=False)
        self.engine.queue = [two]
        self.net.calls.clear()
        self.ask("Quem é ela?", ANA, talk=True)
        self.assertNotIn("Ana", self.sent())

    def test_failure_does_not_block_the_answer(self):
        self.on()
        self.enroll()
        with patch.object(self.engine, "faces", side_effect=faces.Problem("models_missing", "x", 503)):
            self.assertEqual(self.ask("Oi", ANA)["answer"], "Oi.")
        self.engine.ready = False
        self.assertEqual(self.ui.post("/faces/settings", json=dict(enabled=True)).status_code, 503)

    def test_face_gives_no_permission(self):
        self.on()
        self.enroll()
        s.cfg = config(entities=[dict(entity_id="input_boolean.luz", name="Luz", actions=True)])
        self.assertNotIn("person", self.ask("ligue a luz", ANA))
        self.assertEqual(self.net.paths("/api/services"), [])

    def test_report_and_logs_have_no_people(self):
        self.on()
        with self.assertLogs("domus", "INFO") as logs:
            s.log.info("início")
            self.enroll("Zuleica")
            self.ask("Quem sou eu?", ANA)
        self.assertNotIn("Zuleica", "\n".join(logs.output) + self.ui.get("/diagnostics/report").text)

    def test_phrases(self):
        cases = {
            "me": ["Quem sou eu?", "Você me reconhece?", "sabe quem eu sou", "Dominus, quem eu sou?", "Who am I?", "Do you recognize me?", "¿Quién soy?"],
            "who": ["Quem está aí?", "Quem você vê?", "Quem está na câmera?", "Quem é essa pessoa?", "Who is there?", "Who do you see?", "¿Quién está ahí?"],
            "enroll": ["Cadastre meu rosto", "Domus, quero cadastrar a minha face", "aprenda o meu rosto", "Register my face", "Registra mi rostro"],
            "forget": ["Esqueça meu rosto", "Apague o meu rosto", "Forget my face", "Borra mi rostro"],
            None: ["Não cadastre meu rosto", "Quem está na lista de compras?", "Quem foi Santos Dumont?", "Quem é o presidente?",
                   "Como cadastrar meu rosto?", "Quem sou eu para julgar?", "ligue a luz", "Who is Ada Lovelace?", "me conte uma história"],
        }
        for kind, phrases in cases.items():
            for p in phrases:
                self.assertEqual(faces.intent(p), kind, p)
        for language, say in faces.SAY.items():
            self.assertEqual(set(say), set(faces.SAY["pt-BR"]), language)


if __name__ == "__main__":
    unittest.main()
