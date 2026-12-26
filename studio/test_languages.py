"""Idioma de quem fala no painel e nomes que não passam de uma pessoa para outra. Rede simulada."""

import json
import unittest

from fastapi.testclient import TestClient
from testkit import Net, config, reset, s

import faces
import idiomas
import speakers
from policy import norm
from test_faces import Fake as FakeFaces, H
from test_speakers import BIA, Fake, wav

PT, EN, ES = "pt-BR", "en-US", "es-ES"


class Languages(unittest.TestCase):
    def setUp(self):
        reset(config(text="gemini", vision="gemini", gemini="g" * 30, allow_cloud=True, speech="gemini"))
        s.contexts.clear()
        self.net = Net(text="Oi.")
        p = self.net.patch()
        p.start()
        self.addCleanup(p.stop)
        s.voices = speakers.Book(s.DATA / "speakers.bin", s.vault, Fake())
        s.book = faces.Book(s.DATA / "faces.bin", s.vault, FakeFaces())
        self.addCleanup((s.DATA / "speakers.bin").unlink, missing_ok=True)
        self.ui = TestClient(s.app, headers=H(s.ADMIN))

    def ask(self, question, **k):
        self.net.calls.clear()
        return self.ui.post("/ask", json=dict(question=question, talk=True, **k)).json()

    def sent(self):
        return json.dumps([c[2] for c in self.net.calls], ensure_ascii=False)

    def test_detects_the_three_languages(self):
        cases = {
            PT: ["Qual é a capital da França?", "Que horas são?", "O que você está vendo?", "Ligue a luz do escritório", "Bom dia",
                 "Quem ganhou o The Voice ontem?", "Me conte uma piada", "Obrigado", "Como se diz mesa em inglês?", "Por que o céu é azul?", "E o Japão?"],
            EN: ["What is the capital of France?", "What time is it?", "What do you see?", "Turn on the office light", "Good morning",
                 "Who am I?", "Tell me a joke", "Thanks", "Why is the sky blue?", "How do you say mesa in Portuguese?", "Ok, and Japan?", "And you?"],
            ES: ["¿Cuál es la capital de Francia?", "¿Qué hora es?", "Qué estás viendo", "Enciende la luz de la oficina", "Buenos días",
                 "¿Quién soy?", "Cuéntame un chiste", "Gracias", "¿Por qué el cielo es azul?", "¿Y Japón?"],
            "": ["ok", "Alexa", "Netflix", "7 x 8", ""],
        }
        for language, phrases in cases.items():
            for p in phrases:
                self.assertEqual(idiomas.detect(p, norm(p)), language, p)

    def test_only_a_request_locks_the_language(self):
        for p, language in (("Responda em inglês, por favor", EN), ("Fale comigo em espanhol", ES), ("Please answer in Portuguese", PT),
                            ("Háblame en inglés", ""), ("habla conmigo en inglés", EN), ("Como se fala mesa em inglês?", ""),
                            ("Não responda em inglês", ""), ("Fale bom dia em inglês", ""), ("Eu estudo inglês", "")):
            self.assertEqual(idiomas.asked(norm(p)), language, p)

    def test_answers_in_the_language_of_the_question(self):
        for q, language, order in (("What is the capital of France?", EN, "Answer in English."), ("ok", EN, "Answer in English."),
                                   ("¿Cuál es la capital de Francia?", ES, "Responde en español."), ("Que horas são?", PT, "Responda em português")):
            self.assertEqual(self.ask(q)["language"], language, q)
            self.assertIn(order, self.sent())
        self.assertEqual(self.ask("ok", session="outra")["language"], PT)  # conversa nova usa o idioma do painel
        self.assertEqual(s.cfg.language, PT)
        self.assertIn("not connected", self.ask("Turn on the office light")["answer"])
        self.assertIn("Turn on the webcam", self.enable_faces().ask("Who am I?")["answer"])

    def enable_faces(self):
        self.ui.post("/faces/settings", json=dict(enabled=True))
        self.addCleanup((s.DATA / "faces.bin").unlink, missing_ok=True)
        return self

    def test_a_request_lasts_for_the_conversation(self):
        self.assertEqual(self.ask("Responda em inglês: que horas são?")["language"], EN)
        self.assertEqual(self.ask("Qual é a capital da França?")["language"], EN)
        self.assertEqual(self.ask("Pode falar em português de novo")["language"], PT)
        self.assertEqual(self.ask("Qual é a capital da França?")["language"], PT)

    def test_listen_reports_the_language(self):
        self.net.text = "What do you see?"
        self.assertEqual(self.ui.post("/listen", json=dict(audio=wav())).json(), dict(text="What do you see?", language=EN))
        self.assertIn("sem traduzir", self.sent())

    def test_name_does_not_pass_to_the_next_person(self):
        self.ui.post("/speakers/guard", json=dict(enabled=False))  # sem a trava, quem não é reconhecido segue na mesma conversa
        self.addCleanup(self.ui.post, "/speakers/guard", json=dict(enabled=True))
        self.ui.post("/speakers/settings", json=dict(enabled=True, cloud_name=True))
        d = self.ui.post("/speakers/people", json=dict(name="Zuleica", audios=[wav()] * 3, consent=True)).json()
        self.net.text = "Olá, Zuleica! Paris."
        self.ask("Qual é a capital da França?", heard="ok", speaker=d["people"][0]["id"])
        self.assertIn("Zuleica", self.sent())
        self.net.text = "Madri."
        self.ask("E da Espanha?", heard="unknown")
        self.assertNotIn("Zuleica", self.sent())
        self.assertIn("Olá! Paris.", self.sent())  # o assunto continua
        self.assertIn("Não suponha quem", self.sent())
        self.ui.post("/speakers/people", json=dict(name="Bia", audios=[wav(BIA)] * 3, consent=True))


if __name__ == "__main__":
    unittest.main()
