"""Memória: guardar e aprender, apresentar pessoas, separar moradores, registrar o que aconteceu e apagar de verdade. Rede e detector simulados."""

import json
import time
import unittest
from unittest.mock import patch
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from testkit import Net, Shelf, config, new_diary, reset, s

import faces
import recall
from test_faces import ANA, BIA, Fake, face, picture, vec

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
        (s.DATA / "faces.bin").unlink(missing_ok=True)
        self.addCleanup((s.DATA / "faces.bin").unlink, missing_ok=True)
        self.shelf, self.learned, self.read = Shelf(), [], ""
        s.diary = self.past = new_diary(self.shelf)
        self.engine = Fake()
        s.book = faces.Book(s.DATA / "faces.bin", s.vault, self.engine)
        self.ui = TestClient(s.app, headers=H)
        self.ui.__enter__()  # um laço só, para o que corre depois da resposta
        self.addCleanup(self.ui.__exit__, None, None, None)

    def gemini(self, body):
        schema = json.dumps(body.get("generationConfig", {}).get("responseSchema", {}))
        if "replaces" in schema:
            self.read = json.dumps(body, ensure_ascii=False)
            text = json.dumps(dict(facts=self.learned))
        elif "about_me" in schema:
            self.read = json.dumps(body, ensure_ascii=False)
            text = json.dumps(dict(dict(intent="none", text="", targets=[], about_me=False, name=""), **self.found))
        elif schema != "{}":
            text = json.dumps(dict(action="none", intent="none", trigger="none", actions=[], devices=[], explicit=False, more=False))
        else:
            self.prompts.append(body["systemInstruction"]["parts"][0]["text"])
            text = self.text
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})

    def ask(self, question, found=None, **k):
        self.found = found or {}
        return self.ui.post("/ask", json={**dict(question=question, talk=True, chat=True, zone="America/Fortaleza", session="t"), **k}).json()["answer"]

    def settings(self, **k):
        return self.ui.post("/memory/settings", json={**dict(days=365, keep_events=True, keep_talks=True, keep_log=True, learn=False), **k}).json()

    def talks(self):
        return self.past.talks()

    def until(self, ready):
        """O aprendizado corre depois da resposta."""
        for _ in range(100):
            if ready():
                return
            self.ui.get("/memory")
            time.sleep(.01)
        self.fail("não aconteceu a tempo")

    def test_only_keeps_what_was_asked_and_survives_restart(self):
        self.settings()
        self.learned = [dict(text="Gosta de café", about_me=True, replaces=0)]
        self.ask("Eu gosto de café.")
        self.assertEqual(self.past.data.facts, [])
        self.assertIn("Guardei", self.ask("lembra que a chave reserva fica na gaveta", dict(intent="remember", text="A chave reserva fica na gaveta")))
        self.assertNotIn("gaveta", repr(self.shelf.rows))
        s.diary = new_diary(self.shelf)
        self.ask("Onde fica a chave?")
        self.assertIn("A chave reserva fica na gaveta", self.prompts[-1])

    def test_correct_and_forget_leave_no_trace(self):
        self.settings()
        self.ask("lembra que gosto de café com açúcar", dict(intent="remember", text="Gosta de café com açúcar", about_me=True))
        self.ask("Como eu tomo café?")
        self.past.tell("x", "", "como gosto do café?", "Você gosta de café com açúcar.")
        self.assertIn("Corrigi", self.ask("não gosto mais de café com açúcar", dict(intent="correct", text="Gosta de café sem açúcar", targets=[1])))
        self.assertEqual([f.text for f in self.past.data.facts], ["Gosta de café sem açúcar"])
        self.assertNotIn("com açúcar", " ".join(x.a for x in self.talks()))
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
        self.settings()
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

    def test_other_conversations_come_back_and_can_be_refused(self):
        self.ask("Vamos falar da viagem para Natal")
        self.ask("Quanto é dois mais dois?", session="outro")
        self.assertNotIn("viagem para Natal", self.prompts[-1])
        self.ask("e a viagem para Natal?", session="outro")  # sem dizer “lembra”
        self.assertIn("viagem para Natal", self.prompts[-1])
        self.assertIn("não guardo", self.ask("não guarde esta conversa", dict(intent="private")))
        self.ask("um segredo")
        self.assertFalse([x for x in self.talks() if x.session == "t"])
        self.assertEqual(self.settings(keep_talks=False)["talks"], 0)
        self.assertEqual(self.talks(), [])
        self.ask("Lembra do que conversamos?")
        self.assertIn("se liga na tela Memória", self.prompts[-1])

    def test_conversations_of_a_known_person_stay_with_them(self):
        self.past.tell("x", "Ana", "minha consulta é no cardiologista", "Certo.")
        self.past.save()
        zone = ZoneInfo("America/Fortaleza")
        self.assertIn("cardiologista", recall.talks_note(self.past, "lembra da consulta?", "Ana", zone))
        self.assertNotIn("cardiologista", recall.talks_note(self.past, "lembra da consulta?", "", zone))
        self.assertNotIn("cardiologista", recall.talks_note(self.past, "lembra da consulta?", "Bia", zone))
        self.assertNotIn("Ana", repr([r[:6] for r in self.shelf.rows.values()]))

    def test_retention_wipe_and_access(self):
        self.past.expire(NOW * 2)  # o padrão é para sempre
        self.settings()
        self.past.see("sala", 1, now=NOW)
        self.past.see("sala", 1, now=NOW + 5)
        self.past.expire(NOW + 364 * 86400)
        self.assertEqual(len(self.past.data.events), 1)
        self.past.expire(NOW + 366 * 86400)
        self.assertEqual((self.past.data.events, self.past.data.spans), ([], []))
        self.past.tell("x", "", "antiga", "certo", NOW - 400 * 86400)
        self.past.save()
        self.past.expire_talks(NOW)
        self.assertEqual(self.talks(), [])
        d = self.ui.post("/memory/facts", json=dict(text="O gás é trocado em março")).json()
        self.assertEqual(self.ui.post("/memory/facts", json=dict(id=d["facts"][0]["id"], text="O gás é trocado em maio")).json()["facts"][0]["text"], "O gás é trocado em maio")
        self.assertEqual(self.ui.delete("/memory/facts/" + d["facts"][0]["id"]).json()["facts"], [])
        self.assertEqual(self.ui.delete("/memory/facts/" + d["facts"][0]["id"]).status_code, 404)
        self.settings(keep_events=False)
        s.diary.note("alert", "x")
        self.assertEqual(self.ui.get("/memory").json()["events"], [])
        self.assertEqual(TestClient(s.app).get("/memory").status_code, 403)

    def test_learns_from_statements_and_replaces_what_changed(self):
        self.learned = [dict(text="Júlia, irmã do usuário, mora em Natal", about_me=False, replaces=0)]
        self.ask("minha irmã Júlia mora em Natal")
        self.until(lambda: self.past.data.facts)
        self.assertTrue(self.past.data.facts[0].learned)
        self.learned = [dict(text="Júlia, irmã do usuário, mora em Recife", about_me=False, replaces=1)]
        self.ask("minha irmã Júlia mudou para Recife")
        self.until(lambda: "Recife" in self.past.data.facts[0].text)
        self.assertEqual(len(self.past.data.facts), 1)
        self.assertNotIn("Resposta.", self.read)  # quem aprende não lê a resposta do modelo
        self.read = ""
        for said in ("onde minha irmã mora?", "liga a luz", "minha senha é azul"):
            self.ask(said)
        self.ui.get("/memory")
        self.assertEqual(self.read, "")

    def test_noted_is_true_when_it_learned(self):
        self.text, self.learned = "Anotado!", [dict(text="É alérgico a camarão", about_me=True, replaces=0)]
        self.assertEqual(self.ask("eu sou alérgico a camarão"), "Anotado!")
        self.assertEqual([f.text for f in self.past.data.facts], ["É alérgico a camarão"])

    def lara(self):
        self.engine.queue = [[face(vec(BIA))]] * 9
        return self.ask("essa é a Lara, minha filha", dict(intent="introduce", name="Lara", text="Lara é filha do usuário"), image=picture(BIA))

    def test_introduced_person_is_known_in_another_conversation(self):
        self.assertIn("autoriza", self.lara())
        self.assertEqual(s.book.data.people, [])  # nada do rosto antes do sim
        self.assertIn("reconhecer", self.ask("sim, ela autoriza", image=picture(BIA)))
        self.assertEqual([(p.name, len(p.vectors)) for p in s.book.data.people], [("Lara", 2)])
        self.assertTrue(s.book.enabled)
        s.memory.clear()
        self.engine.queue = [[face(vec(BIA))]]
        self.assertIn("Lara. Lara é filha do usuário.", self.ask("quem é essa?", image=picture(BIA), session="outra"))
        self.ask("quem é Lara?", session="outra")
        self.assertIn("Lara é filha do usuário", self.prompts[-1])

    def test_introduction_without_consent_or_clear_face(self):
        self.lara()
        self.assertIn("não guardei o rosto", self.ask("não"))
        self.lara()
        self.ask("que horas são?")  # mudou de assunto: o pedido caduca
        self.ask("sim")
        self.assertEqual((s.book.data.people, s.book.enabled), ([], False))
        self.assertEqual([f.text for f in self.past.data.facts], ["Lara é filha do usuário"])
        self.engine.queue = [[face(vec(BIA)), face(vec(ANA))]]
        self.assertIn("mais de um rosto", self.ask("essa é a Lara", dict(intent="introduce", name="Lara"), image=picture(BIA)))

    def test_every_dialogue_is_recorded_for_review(self):
        self.settings()
        log = lambda **k: self.ui.get("/memory/log", params=dict(zone="America/Fortaleza", **k)).json()["items"]
        self.ask("=qual a capital da França?")
        self.ask("lembra que a chave fica na gaveta", dict(intent="remember", text="A chave fica na gaveta"))
        self.ask("esquece a chave", dict(intent="forget", targets=[1]))
        with patch.object(s, "converse", side_effect=s.HTTPException(502, "Ollama fora do ar")):
            self.ui.post("/ask", json=dict(question="oi", chat=True, session="t"))
        voice = TestClient(s.voice, headers={"Authorization": "Bearer " + s.VOICE})
        voice.post("/voice", json=dict(action="ask", device="d" * 64, question="oi da alexa"))
        items = log()
        self.assertEqual([x["q"] for x in items], ["oi da alexa", "oi", "esquece a chave", "lembra que a chave fica na gaveta", "=qual a capital da França?"])
        self.assertTrue(items[1]["failed"])
        self.assertEqual((items[0]["channel"], items[4]["a"]), ("Alexa", "Resposta."))
        self.assertEqual([x["q"] for x in log(find="GAVETA")], ["esquece a chave", "lembra que a chave fica na gaveta"])
        self.assertEqual(log(day="2020-01-01"), [])
        self.assertEqual(len(log(before=items[2]["at"])), 2)
        self.assertNotIn("gaveta", repr(self.shelf.rows))
        sheet = self.ui.get("/memory/log.csv").text
        self.assertIn("'=qual a capital", sheet)  # a planilha não executa fórmula falada
        self.assertEqual(TestClient(s.app).get("/memory/log.csv").status_code, 403)
        self.ask("oi")
        self.assertNotIn("gaveta", self.prompts[-1])  # esquecido continua fora da conversa
        self.assertEqual(self.ui.delete("/memory/log").json()["logs"], 0)

    def test_record_skips_secrets_and_refused_conversations(self):
        self.settings()
        self.ask("meu nome é Zé")
        self.ask("a senha do wifi é azul42")
        self.ask("não guarde esta conversa", dict(intent="private"))
        self.ask("um segredo")
        self.ask("oi", session="outra")
        self.ask("minha senha é verde99", session="outra")
        items = self.ui.get("/memory/log").json()["items"]
        self.assertEqual([(x["q"], x["hidden"]) for x in items], [("[fala com senha ou código: não guardada]", False), ("oi", False), ("", True), ("", True)])
        self.settings(keep_log=False)
        self.ask("oi", session="outra")
        self.assertEqual(self.ui.get("/memory/log").json()["items"], [])

    def test_who_spoke_is_written_here_not_sent(self):
        self.assertEqual(recall.signed("Lara é filha do usuário", "Ana"), "Lara é filha de Ana")
        self.assertEqual(recall.signed("O usuário torce para o Fortaleza", "Ana"), "Ana torce para o Fortaleza")
        self.assertEqual(recall.signed("Lara é filha do usuário", ""), "Lara é filha do usuário")

    def test_periods(self):
        day = lambda q: tuple(f"{datetime.fromtimestamp(x, ZONE):%d/%m/%y}" for x in recall.period(q, NOW, ZONE))  # sábado, 26/12/2026
        for q, want in {
            "o que aconteceu ontem?": ("25/12/26", "26/12/26"), "e na semana passada?": ("14/12/26", "21/12/26"), "no mês passado": ("01/11/26", "01/12/26"),
            "há três dias": ("23/12/26", "24/12/26"), "nos últimos 10 dias": ("16/12/26", "26/12/26"), "na segunda": ("21/12/26", "22/12/26"),
            "no dia 30": ("30/11/26", "01/12/26"), "dia 12 de junho": ("12/06/26", "13/06/26"), "em março": ("01/03/26", "01/04/26"), "last week": ("14/12/26", "21/12/26"),
        }.items():
            self.assertEqual(day(q), want, q)
        for q in ("pela segunda vez", "o que você sabe?", "dia 31 de fevereiro"):
            self.assertIsNone(recall.period(q, NOW, ZONE), q)

    def test_long_history_is_summed_by_day(self):
        for i in range(100):
            self.past.note("device", "Luz: ligado pelo Domus", NOW - 40 * 86400 + i * 60)
        for i in range(60):
            self.past.note("device", "Luz: desligado pelo Domus", NOW - 3600 + i)
        note = recall.events_note(self.past, "quantas vezes liguei a luz?", {}, ZONE, NOW)
        self.assertIn("Luz: ligado pelo Domus 100×", note)

    def test_database_offline_and_back(self):
        self.shelf.off = True
        self.assertIn("fora do ar", self.ask("lembra que o gás acabou", dict(intent="remember", text="O gás acabou")))
        self.assertEqual(self.past.data.facts, [])
        self.assertEqual(self.ask("oi, tudo bem?"), "Resposta.")
        self.shelf.off = False
        self.ask("oi de novo")
        self.assertIn("oi, tudo bem?", [x.q for x in self.talks()])  # nada se perdeu
        s.diary = recall.Book(self.shelf, s.vault)  # ainda não abriu
        self.ask("quem é Lara?")
        self.assertIn("fora do ar", self.prompts[-1])

    def test_wrong_key_keeps_everything(self):
        self.past.put("O lixo passa na terça")
        before = dict(self.shelf.rows)
        other = recall.Book(self.shelf, Fernet(Fernet.generate_key()))
        other.open()
        self.assertTrue(other.broken)
        with self.assertRaises(faces.Problem):
            other.put("x y")
        self.assertEqual(self.shelf.rows, before)

    def test_old_file_moves_to_the_database(self):
        old = s.DATA / "recall.bin"
        self.addCleanup(old.unlink, missing_ok=True)
        old.write_bytes(s.vault.encrypt(json.dumps(dict(
            version=1, days=7, keep_talks=False, facts=[dict(id="m-" + "a" * 12, text="O portão emperra", person="", at=NOW)], talks=[], spans=[],
            events=[dict(at=time.time(), end=time.time(), kind="alert", camera="", text="Aviso", people=0, who=[])])).encode()))
        new_diary(self.shelf, old)
        self.assertFalse(old.exists())
        again = new_diary(self.shelf)
        self.assertEqual(([f.text for f in again.data.facts], [e.text for e in again.data.events], again.data.keep_talks), (["O portão emperra"], ["Aviso"], True))


if __name__ == "__main__":
    unittest.main()
