"""Memória: guardar só a pedido, separar pessoas, registrar o que aconteceu e apagar de verdade. Rede e detector simulados."""

import json
import time
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
from fastapi.testclient import TestClient
from testkit import Net, config, reset, s

import faces
import recall
from test_faces import ANA, Fake, face, picture, vec

H = {"Authorization": "Bearer " + s.ADMIN}
ZONE = ZoneInfo("America/Fortaleza")
NOW = datetime(2026, 12, 26, 15, 0, tzinfo=ZONE).timestamp()


class Recall(unittest.TestCase):
    def setUp(self):
        reset(config(text="gemini", vision="gemini", gemini="g" * 30, allow_cloud=True))
        for d in (s.contexts, s.memory, s.watch, s.tracks):
            d.clear()
        self.net, self.found, self.text, self.prompts = Net(), {}, "Resposta.", []
        self.net.gemini = self.gemini
        p = self.net.patch()
        p.start()
        self.addCleanup(p.stop)
        for name in ("recall.bin", "faces.bin"):
            (s.DATA / name).unlink(missing_ok=True)
            self.addCleanup((s.DATA / name).unlink, missing_ok=True)
        s.diary = self.past = recall.Book(s.DATA / "recall.bin", s.vault)
        self.addCleanup(setattr, s, "diary", recall.Book(s.DATA / "nenhum.bin", s.vault))
        self.engine = Fake()
        s.book = faces.Book(s.DATA / "faces.bin", s.vault, self.engine)
        self.ui = TestClient(s.app, headers=H)

    def gemini(self, body):
        schema = json.dumps(body.get("generationConfig", {}).get("responseSchema", {}))
        if "about_me" in schema:
            self.read = json.dumps(body, ensure_ascii=False)
            text = json.dumps(dict(dict(intent="none", text="", targets=[], about_me=False), **self.found))
        elif schema != "{}":
            text = json.dumps(dict(action="none", intent="none", trigger="none", actions=[], devices=[], explicit=False, more=False))
        else:
            self.prompts.append(body["systemInstruction"]["parts"][0]["text"])
            text = self.text
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})

    def ask(self, question, found=None, **k):
        self.found = found or {}
        return self.ui.post("/ask", json={**dict(question=question, talk=True, chat=True, zone="America/Fortaleza", session="t"), **k}).json()["answer"]

    def test_only_keeps_what_was_asked_and_survives_restart(self):
        self.ask("Eu gosto de café.")
        self.assertEqual(self.past.data.facts, [])
        self.assertIn("Guardei", self.ask("lembra que a chave reserva fica na gaveta", dict(intent="remember", text="A chave reserva fica na gaveta")))
        raw = (s.DATA / "recall.bin").read_bytes()
        self.assertNotIn(b"gaveta ", raw)
        s.diary = recall.Book(s.DATA / "recall.bin", s.vault)
        self.ask("Onde fica a chave?")
        self.assertIn("A chave reserva fica na gaveta", self.prompts[-1])

    def test_correct_and_forget_leave_no_trace(self):
        self.ui.post("/memory/settings", json=dict(days=7, keep_talks=True))
        self.ask("lembra que gosto de café com açúcar", dict(intent="remember", text="Gosta de café com açúcar", about_me=True))
        self.ask("Como eu tomo café?")
        self.past.tell("x", "", "como gosto do café?", "Você gosta de café com açúcar.")
        self.assertIn("Corrigi", self.ask("não gosto mais de café com açúcar", dict(intent="correct", text="Gosta de café sem açúcar", targets=[1])))
        self.assertEqual([f.text for f in self.past.data.facts], ["Gosta de café sem açúcar"])
        self.assertNotIn("com açúcar", " ".join(x.a for x in self.past.data.talks))
        self.assertNotIn(("panel", "talk"), s.memory)
        self.assertIn("Esqueci", self.ask("esquece aquilo do café", dict(intent="forget", targets=[1])))
        self.ask("Como eu gosto do café?")
        self.assertNotIn("sem açúcar", self.prompts[-1])
        self.assertIn("Não achei", self.ask("esquece a viagem", dict(intent="forget", targets=[9])))

    def test_personal_memory_needs_the_person(self):
        self.ui.post("/faces/settings", json=dict(enabled=True, cloud_name=True))
        self.ui.post("/faces/people", json=dict(name="Ana", images=[picture(ANA)] * 3, consent=True))
        self.engine.queue = [[face(vec(ANA))]] * 9
        photo = picture(ANA)
        self.ask("lembra que minha comida favorita é lasanha", dict(intent="remember", text="Comida favorita: lasanha", about_me=True), image=photo)
        self.assertEqual(self.past.data.facts[0].person, "Ana")
        self.ask("Qual é minha comida favorita?", image=photo)
        self.assertIn("lasanha", self.prompts[-1])
        self.ask("Qual é minha comida favorita?")
        self.assertNotIn("lasanha", self.prompts[-1])
        self.assertIn("não reconheceu", self.prompts[-1])
        self.ask("esquece minha comida favorita", dict(intent="forget", targets=[1]))  # sem reconhecer, nem vê nem apaga
        self.assertNotIn("lasanha", self.read)
        self.assertEqual(len(self.past.data.facts), 1)

    def test_model_cannot_claim_and_secrets_stay_out(self):
        self.text = "Pronto, anotei!"
        self.assertIn("Quer que eu guarde", self.ask("minha comida favorita é lasanha"))
        self.assertEqual(self.past.data.facts, [])
        self.assertIn("Guardei", self.ask("sim", dict(intent="remember", text="Comida favorita: lasanha")))
        self.assertIn("minha comida favorita é lasanha", self.read)
        self.ui.delete("/memory/facts")
        self.assertIn("Não guardo senhas", self.ask("lembra que a senha do wifi é azul", dict(intent="remember", text="A senha do wifi é azul")))
        self.assertEqual(self.past.data.facts, [])

    def test_visits_join_and_single_frames_do_not_count(self):
        p = self.past
        p.see("sala", 1, now=NOW)
        p.see("sala", 0, now=NOW + 2)
        self.assertEqual(p.data.events, [])  # uma imagem só pode ser engano
        for i in range(10):
            p.see("sala", 1 + (i == 4), ["Ana"] if i == 3 else [], NOW + 10 + i * 3)
        for i in range(5):
            p.see("sala", 0, now=NOW + 40 + i * 3)
        p.see("sala", 1, now=NOW + 60)  # voltou logo: mesma visita
        self.assertEqual([(e.at, e.end, e.people, e.who) for e in p.data.events], [(NOW + 10, NOW + 60, 2, ["Ana"])])
        p.see("sala", 0, now=NOW + 600)
        self.assertEqual(len(p.data.spans), 2)  # ficou sem ver por minutos: dois períodos

    def test_history_says_when_nobody_was_watching(self):
        for i in range(4):
            self.past.see("webcam", 1, ["Ana"], NOW - 86400 + i * 20)
        note = recall.events_note(self.past, "o que aconteceu ontem?", {"webcam": "Sala"}, ZONE, NOW)
        self.assertIn("sexta 25/12 15:00 a 15:01 · Sala: 1 pessoa(s) (Ana)", note)
        self.assertIn("não vigiava", note)
        today = recall.events_note(self.past, "o que aconteceu hoje?", {}, ZONE, NOW)
        self.assertIn("nada registrado", today)
        self.assertIn("vigiando: nenhum", today)
        self.assertEqual(recall.events_note(self.past, "Quanto é dois mais dois?", {}, ZONE, NOW), "")

    def test_names_only_reach_google_with_permission(self):
        self.ui.post("/faces/settings", json=dict(enabled=True, cloud_name=False))
        self.ui.post("/faces/people", json=dict(name="Ana", images=[picture(ANA)] * 3, consent=True))
        for i in range(3):
            self.past.see("webcam", 1, ["Ana"], time.time() - 30 + i * 10)
        self.ask("quem apareceu na câmera?")
        self.assertIn("pessoa(s)", self.prompts[-1])
        self.assertNotIn("Ana", self.prompts[-1])

    def test_conversations_are_opt_in_and_can_be_refused(self):
        self.ask("Vamos falar da viagem para Natal")
        self.assertEqual(self.past.data.talks, [])
        self.ask("Lembra do que conversamos?")
        self.assertIn("se liga na tela Memória", self.prompts[-1])
        self.ui.post("/memory/settings", json=dict(days=7, keep_talks=True))
        self.ask("Vamos falar da viagem para Natal")
        self.ask("O que falamos sobre a viagem?", session="outro")
        self.assertIn("viagem para Natal", self.prompts[-1])
        self.assertIn("não guardo", self.ask("não guarde esta conversa", dict(intent="private")))
        self.ask("um segredo")
        self.assertFalse([x for x in self.past.data.talks if x.session == "t"])
        self.assertEqual(self.ui.post("/memory/settings", json=dict(days=7, keep_talks=False)).json()["talks"], 0)

    def test_retention_wipe_and_access(self):
        self.past.see("sala", 1, now=NOW)
        self.past.see("sala", 1, now=NOW + 5)
        self.past.expire(NOW + 6 * 86400)
        self.assertEqual(len(self.past.data.events), 1)
        self.past.expire(NOW + 8 * 86400)
        self.assertEqual((self.past.data.events, self.past.data.spans), ([], []))
        d = self.ui.post("/memory/facts", json=dict(text="O gás é trocado em março")).json()
        self.assertEqual(self.ui.post("/memory/facts", json=dict(id=d["facts"][0]["id"], text="O gás é trocado em maio")).json()["facts"][0]["text"], "O gás é trocado em maio")
        self.assertEqual(self.ui.delete("/memory/facts/" + d["facts"][0]["id"]).json()["facts"], [])
        self.assertEqual(self.ui.delete("/memory/facts/" + d["facts"][0]["id"]).status_code, 404)
        self.ui.post("/memory/settings", json=dict(days=0, keep_talks=False))
        s.diary.note("alert", "x")
        self.assertEqual(self.ui.get("/memory").json()["events"], [])
        self.assertEqual(TestClient(s.app).get("/memory").status_code, 403)


if __name__ == "__main__":
    unittest.main()
