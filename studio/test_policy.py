"""Rota, câmera e alvo a partir da fala. Sem rede."""

import unittest

import policy as p
from models import Camera, Entity, Terminal

ESC = Camera(id="esc", name="Mesa", room="Escritório", kind="synthetic")
COZ = Camera(id="coz", name="Fogão", room="Cozinha", kind="synthetic")
L1 = Entity(entity_id="light.a", name="Luz do escritório", room="Escritório", actions=True)
L2 = Entity(entity_id="light.b", name="Luz da cozinha", room="Cozinha", actions=True)


def term(**k):
    base = dict(id="t", name="T", camera=True, cameras=["esc"], entities=True, actions=True)
    return Terminal(**{**base, **k})


def go(q, t=None, ctx=None, cams=(ESC, COZ), ents=(L1, L2), **k):
    return p.decide(q, t or term(), list(cams), list(ents), ctx or {}, **{"actions": True, **k})


class Policy(unittest.TestCase):
    def test_general_questions_do_not_open_camera(self):
        for q in ("Quanto é sete vezes oito?", "Por que o céu é azul?", "Quanto custa uma câmera da Hikvision?",
                  "O que é uma imagem vetorial?", "Há vida em Marte?", "Quem inventou a câmera?"):
            self.assertEqual(go(q).kind, "ask", q)

    def test_camera_questions(self):
        for q in ("O que você vê no escritório?", "Na câmera, há algum pacote?", "Tem alguém aí?",
                  "Há uma caixa no escritório?", "Verifique a câmera", "Tem alguém em casa?",
                  "O que você vê na frente?", "Tem gente no local?", "Tem alguém na minha câmera?"):
            d = go(q)
            self.assertEqual((d.kind, d.camera and d.camera.id), ("camera", "esc"), q)

    def test_never_substitutes_camera(self):
        for q in ("O que você vê na garagem?", "Descreva a garagem na câmera", "Verifique a câmera da piscina",
                  "Tem alguém na câmera do laboratório?", "O que você vê no laboratório?"):
            d = go(q)
            self.assertEqual((d.kind, d.refused), ("say", True), q)
        self.assertTrue(go("O que você vê na cozinha?").refused)  # existe, mas não é deste terminal
        self.assertTrue(go("x", action="camera", camera_id="coz").refused)
        self.assertTrue(go("O que você vê?", term(camera=False)).refused)

    def test_ambiguous_camera_asks_then_resolves(self):
        t = term(cameras=["esc", "coz"])
        d = go("O que você vê?", t)
        self.assertEqual(d.waiting[0], "camera")
        d2 = go("na cozinha", t, dict(waiting=d.waiting))
        self.assertEqual((d2.camera.id, d2.question), ("coz", "O que você vê?"))
        self.assertEqual(go("O que você vê?", term(cameras=["esc", "coz"], room="Cozinha")).camera.id, "coz")

    def test_again_and_same_photo(self):
        ctx = dict(camera="esc", question="Há uma caixa?")
        d = go("E agora?", ctx=ctx)
        self.assertEqual((d.kind, d.question, d.reuse), ("camera", "Há uma caixa?", False))
        self.assertIn("expirou", go("Na mesma foto, qual a cor?", ctx=ctx).speech)
        self.assertTrue(go("Na mesma foto, qual a cor?", ctx=dict(ctx, frame="x")).reuse)
        self.assertEqual(go("E agora?").kind, "say")

    def test_actions(self):
        d = go("Ligue a luz")
        self.assertEqual((d.kind, d.waiting[0]), ("say", "action"))
        d2 = go("a da cozinha", ctx=dict(waiting=d.waiting))
        self.assertEqual((d2.kind, d2.entity.entity_id, d2.on), ("action", "light.b", True))
        d = go("Desligue a luz do escritório")
        self.assertEqual((d.entity.entity_id, d.on), ("light.a", False))
        for q in ("Ligue a luz da garagem", "Apague todas as luzes", "Abra o portão", "Destranque a porta"):
            self.assertTrue(go(q).refused, q)
        self.assertTrue(go("Ligue a luz da cozinha", term(actions=False)).refused)
        self.assertTrue(go("Ligue a luz da cozinha", actions=False).refused)

    def test_clarification_is_not_an_open_command(self):
        waiting = go("Ligue a luz").waiting
        for text in ("Não ligue a luz da cozinha", "O que você vê na cozinha?", "Abra a porta da cozinha"):
            self.assertNotEqual(go(text, ctx=dict(waiting=waiting)).kind, "action")
        self.assertFalse(go("Desligue a luz da cozinha", ctx=dict(waiting=waiting)).on)
        for text in ("Ligue a TV da cozinha", "Ligue a luz da cozinha e a do escritório",
                     "Ligue a luz da oficina"):
            self.assertTrue(go(text, ents=[L2]).refused)
        self.assertTrue(go("Veja a cozinha", action="camera", camera_id="esc").refused)

    def test_cloud_request_is_refused(self):
        self.assertTrue(go("Envie essa foto ao Gemini").refused)

    def test_explicit_ask_stays_text(self):
        self.assertEqual(go("O que você vê no escritório?", action="ask").kind, "ask")


if __name__ == "__main__":
    unittest.main()
