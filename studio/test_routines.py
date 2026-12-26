"""Rotinas: conversa, horários, vigilância com várias câmeras, alertas e limites. Detector, rostos e casa simulados."""

import asyncio
import json
import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import httpx
from fastapi.testclient import TestClient
from testkit import Net, config, reset, s

import faces
import routines
from test_faces import ANA, BIA, Fake, face, picture, vec

H = {"Authorization": "Bearer " + s.ADMIN}
LUZ = dict(entity_id="light.a", name="Luz do escritório", room="Escritório", actions=True)
PORTAO = dict(entity_id="switch.portao", name="Portão", actions=True)
LEFT, RIGHT = [.1, .2, .25, .7], [.6, .2, .25, .7]


class Looker:
    ready, boxes = True, []

    def available(self):
        return self.ready

    def find(self, frame):
        return self.boxes


class Routines(unittest.TestCase):
    def setUp(self):
        reset(config(text="gemini", vision="gemini", gemini="g" * 30, allow_cloud=True, ha_token="h", allow_actions=True, entities=[LUZ, PORTAO],
                     cameras=[dict(id="sala", name="Sala", kind="synthetic"), dict(id="coz", name="Cozinha", kind="synthetic")]))
        for d in (s.contexts, s.memory, s.watch, s.tracks):
            d.clear()
        self.net, self.found, self.text = Net(), {}, "Resposta."
        self.net.gemini = self.gemini
        p = self.net.patch()
        p.start()
        self.addCleanup(p.stop)
        for name in ("routines.bin", "faces.bin"):
            (s.DATA / name).unlink(missing_ok=True)
            self.addCleanup((s.DATA / name).unlink, missing_ok=True)
        s.plans = routines.Book(s.DATA / "routines.bin", s.vault)
        s.looker = self.looker = Looker()
        self.engine = Fake()
        s.book = faces.Book(s.DATA / "faces.bin", s.vault, self.engine)
        self.ui = TestClient(s.app, headers=H)
        self.now = 1_798_300_000.0

    def gemini(self, body):
        schema = json.dumps(body.get("generationConfig", {}).get("responseSchema", {}))
        if "intent" in schema:
            text = json.dumps(dict(dict(intent="none", target=0, trigger="", actions=[]), **self.found))
        elif schema != "{}":
            text = json.dumps(dict(action="none", devices=[], explicit=False, more=False))
        else:
            text = self.text
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})

    def ask(self, question, found=None, **k):
        self.found = found or {}
        return self.ui.post("/ask", json={**dict(question=question, talk=True, chat=True, zone="America/Fortaleza"), **k}).json()

    def enroll(self, name="José", tone=ANA):
        self.ui.post("/faces/settings", json=dict(enabled=True, cloud_name=True))
        return self.ui.post("/faces/people", json=dict(name=name, images=[picture(tone)] * 3, consent=True)).json()["people"][-1]["id"]

    def plan(self, **trigger):
        k = {f: trigger.pop(f) for f in ("actions", "start", "end") if f in trigger}
        r = self.ui.post("/routines", json=dict(name="Teste", trigger={**dict(type="camera"), **trigger}, **{**dict(actions=[dict(type="alert")]), **k}))
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["routines"][-1]

    def see(self, camera, boxes, who=(), after=2, tone=120):
        """Passa o tempo e mostra uma imagem: boxes são corpos, who são os rostos visíveis (vetor, caixa)."""
        self.now += after
        self.looker.boxes = boxes
        self.engine.queue = [[dict(face(v), box=[int(b[0] * 640 + 40), int(b[1] * 480 + 10), 60, 60]) for v, b in who]]
        asyncio.run(s.look(camera, s.np.full((480, 640, 3), tone, s.np.uint8), self.now))

    def alerts(self, kind="alert"):
        return [a["text"] for a in self.ui.get("/alerts").json() if a["kind"] == kind][::-1]

    # ── Vigilância ────────────────────────────────────────────────────────

    def test_leaving_alerts_once_and_needs_time(self):
        self.plan(label="seu pai", wait=20)
        for _ in range(5):
            self.see("webcam", [])
        self.assertEqual(self.alerts(), [])  # nunca esteve ali: não saiu
        for _ in range(3):
            self.see("webcam", [LEFT])
        for _ in range(8):
            self.see("webcam", [])  # 16 s
        self.assertEqual(self.alerts(), [])
        for _ in range(20):
            self.see("webcam", [])
        self.assertEqual(self.alerts(), ["Atenção! Seu pai saiu da vista das câmeras."])

    def test_moving_between_cameras_is_not_leaving(self):
        who = self.enroll()
        self.plan(who=who, label="seu pai", wait=10)
        for _ in range(3):
            self.see("sala", [LEFT], [(vec(ANA), LEFT)])
            self.see("coz", [], after=0)
        for _ in range(4):  # de costas, sem rosto, na outra câmera que estava vazia
            self.see("sala", [])
            self.see("coz", [RIGHT], after=0)
        for _ in range(10):
            self.see("sala", [])
            self.see("coz", [RIGHT], [(vec(ANA), RIGHT)], after=0)
        self.assertEqual(self.alerts(), [])
        for _ in range(12):
            self.see("sala", [])
            self.see("coz", [], after=0)
        self.assertEqual(self.alerts(), ["Atenção! Seu pai saiu da vista das câmeras. A última vez foi em: Cozinha."])

    def test_follows_the_body_but_not_another_person(self):
        who = self.enroll()
        self.enroll("Bia", BIA)
        self.plan(who=who, label="José", wait=10)
        for _ in range(2):
            self.see("webcam", [LEFT, RIGHT], [(vec(ANA), LEFT), (vec(BIA), RIGHT)])
        for _ in range(20):
            self.see("webcam", [LEFT, RIGHT], [(vec(BIA), RIGHT)])  # virou de costas, mas continua ali
        self.assertEqual(self.alerts(), [])
        for _ in range(12):
            self.see("webcam", [RIGHT], [(vec(BIA), RIGHT)])  # saiu; ficou só a outra pessoa
        self.assertEqual(self.alerts(), ["Atenção! José saiu da vista das câmeras."])

    def test_appears_window_and_devices(self):
        self.plan(event="appears", start="18:00", end="06:00", actions=[dict(type="alert"), dict(type="device", entity_id="light.a", on=True)])
        local = lambda h: datetime(2026, 12, 26, h, 0, tzinfo=ZoneInfo("America/Sao_Paulo")).timestamp()
        self.now = local(15)
        for _ in range(4):
            self.see("sala", [LEFT])
        self.assertEqual((self.alerts(), self.net.states), ([], {}))
        self.now = local(20)
        for _ in range(4):
            self.see("sala", [LEFT])
        self.assertEqual((self.alerts(), self.net.states), (["Alguém apareceu em: Sala."], {"light.a": "on"}))

    def test_blind_camera_is_said_and_never_taken_as_leaving(self):
        self.plan(wait=5, cameras=["sala"])
        for _ in range(3):
            self.see("sala", [LEFT])
        for _ in range(30):
            self.see("sala", [], tone=0)
        self.assertEqual(self.alerts(), [])
        self.assertIn("escura", self.alerts("lost")[0])
        self.see("sala", [LEFT])
        for t in (30, 60, 90):
            asyncio.run(s.tick(self.now + t))
        lost = self.alerts("lost")
        self.assertEqual((len(lost), "Parei de ver a câmera “Sala”" in lost[1]), (2, True))
        self.see("sala", [LEFT], after=95)
        self.assertEqual(self.alerts(), [])
        self.ui.post("/watch/stop")

    def test_attention_follows_people(self):
        self.plan()
        self.see("sala", [LEFT])
        self.assertEqual(s.pace("sala", self.now), 2)
        for _ in range(40):
            self.see("coz", [])
            self.see("sala", [LEFT], after=0)
        self.assertEqual(s.pace("coz", self.now), 4)
        self.see("sala", [])
        self.assertEqual((s.pace("coz", self.now), s.pace("sala", self.now)), (1.5, 1.5))

    def test_webcam_frames_and_limits(self):
        send = lambda **k: self.ui.post("/watch/frame", json=dict(image=picture(120), **k))
        self.assertEqual(send().json()["code"], "idle")
        self.plan()
        self.looker.boxes = [LEFT]
        d = send(camera="usb-0a1b2c3d", name="Câmera do quarto").json()
        self.assertEqual((d["name"], d["people"], d["on"]), ("Câmera do quarto", 1, True))
        self.assertEqual(send(camera="sala").status_code, 422)  # câmera IP não vem pelo painel
        raw = (s.DATA / "routines.bin").read_bytes()
        self.assertNotIn(b'"quarto"', raw)
        for route in ("/routines", "/alerts", "/watch/stop"):
            self.assertEqual(TestClient(s.app).get(route).status_code in (403, 405), True)
            self.assertEqual(TestClient(s.voice, headers=H).post(route, json={}).status_code, 404)

    # ── Horários ──────────────────────────────────────────────────────────

    def test_time_routines(self):
        zone = ZoneInfo("America/Fortaleza")
        at = lambda d, h, m, sec=0: datetime(2026, 12, d, h, m, sec, tzinfo=zone).timestamp()
        k = dict(name="Noite", zone="America/Fortaleza", actions=[dict(type="say", text="Hora do remédio."), dict(type="device", entity_id="light.a", on=False)])
        self.ui.post("/routines", json=dict(k, trigger=dict(type="time", at="22:00", days=[5])))  # 26/12/2026 é sábado
        for moment in (at(26, 21, 59), at(26, 22, 0, 5), at(26, 22, 0, 8), at(26, 22, 1), at(27, 22, 0)):
            asyncio.run(s.tick(moment))
        self.assertEqual((self.alerts("say"), self.net.states), (["Hora do remédio."], {"light.a": "off"}))
        self.ui.post("/routines", json=dict(k, trigger=dict(type="time", at="07:00", date="2026-12-28")))
        for moment in (at(27, 7, 0), at(28, 7, 0, 30), at(28, 7, 1)):
            asyncio.run(s.tick(moment))
        self.assertEqual(len(self.alerts("say")), 2)
        self.assertEqual([r["enabled"] for r in self.ui.get("/routines").json()["routines"] if r["trigger"]["date"]], [False])
        for bad in (dict(at=""), dict(at="25:00"), dict(at="10:00", days=[9])):
            self.assertEqual(self.ui.post("/routines", json=dict(k, trigger=dict(type="time", **bad))).status_code, 422)
        self.assertEqual(self.ui.post("/routines", json=dict(k, zone="Marte/Base", trigger=dict(type="time", at="10:00"))).status_code, 422)

    # ── Conversa ──────────────────────────────────────────────────────────

    def test_watch_created_by_talking(self):
        self.enroll()
        said = dict(intent="create", name="Pai", trigger="camera", event="leaves", who="meu pai", actions=[dict(type="alert")])
        d = self.ask("fica de olho na câmera e se meu pai sair me chama", said)
        self.assertEqual(d["answer"], "Quem é seu pai nos rostos cadastrados? Tenho José. Se preferir, diga “qualquer pessoa”.")
        d = self.ask("é o José")
        self.assertIn("Entendi: quando seu pai sair da vista das câmeras, chamo você. Posso ligar a câmera", d["answer"])
        self.assertEqual(self.ui.get("/routines").json()["routines"], [])  # nada vigia antes do sim
        d = self.ask("sim, pode começar")
        self.assertEqual((d["action"], d["model"]), ("watch", "rotinas"))
        r, = self.ui.get("/routines").json()["routines"]
        self.assertEqual((r["trigger"]["label"], bool(r["trigger"]["who"]), r["enabled"]), ("seu pai", True, True))
        d = self.ask("muda essa rotina pra valer só à noite", dict(intent="edit", target=1, start="18:00", end="06:00"))
        r, = self.ui.get("/routines").json()["routines"]
        self.assertEqual((r["start"], r["end"], r["trigger"]["label"]), ("18:00", "06:00", "seu pai"))
        self.assertIn("Pausei", self.ask("pausa a rotina do meu pai", dict(intent="pause", target=1))["answer"])
        self.assertIn("Apago a rotina “Pai”?", self.ask("apaga a rotina do meu pai", dict(intent="delete", target=1))["answer"])
        self.assertIn("Tudo bem", self.ask("não")["answer"])
        self.ask("apaga a rotina do meu pai", dict(intent="delete", target=1))
        self.assertIn("Apaguei", self.ask("sim")["answer"])
        self.assertEqual(self.ui.get("/routines").json()["routines"], [])

    def test_unknown_face_offers_anyone(self):
        d = self.ask("me avisa se um idoso sair", dict(intent="create", trigger="camera", event="leaves", who="um idoso", actions=[dict(type="alert")]))
        self.assertIn("Ainda não reconheço pelo rosto: um idoso", d["answer"])
        self.assertIn("quando alguém sair", self.ask("sim")["answer"])
        self.ask("pode")
        self.assertEqual(self.ui.get("/routines").json()["routines"][0]["trigger"]["who"], "")

    def test_orders_for_later(self):
        d = self.ask("apaga a luz do escritório às 22h todo dia", dict(intent="create", name="Luz", trigger="time", at="22:00", actions=[dict(type="device", device=1, on=False)]))
        self.assertEqual(d["answer"], "Pronto, salvei a rotina “Luz”: todo dia às 22:00, desligo Luz do escritório.")
        self.assertEqual(self.net.states, {})
        d = self.ask("me lembra amanhã de ligar pro médico", dict(intent="create", trigger="time", date="2030-01-02", actions=[dict(type="say", text="Ligar para o médico.")]))
        self.assertEqual(d["answer"], "A que horas?")
        self.assertIn("em 02/01 às 09:00", self.ask("às nove", dict(intent="edit", target=0, at="09:00"))["answer"])
        d = self.ask("abre o portão às 7h", dict(intent="create", trigger="time", at="07:00", actions=[dict(type="device", device=2, on=True)]))
        self.assertIn("Não coloco Portão em rotina", d["answer"])
        self.assertEqual(self.ui.post("/routines", json=dict(name="x", trigger=dict(type="time", at="07:00"), actions=[dict(type="device", entity_id="switch.portao")])).status_code, 422)

    def test_other_subjects_pass_and_draft_is_dropped(self):
        self.assertEqual(self.ask("quando foi a independência do Brasil?")["answer"], "Resposta.")
        self.ask("me lembra de uma coisa", dict(intent="create", trigger="time", actions=[dict(type="say", text="x")]))
        self.assertEqual(self.ask("deixa pra lá")["answer"], "Tudo bem, não salvei.")
        self.ask("me lembra de uma coisa", dict(intent="create", trigger="time", actions=[dict(type="say", text="x")]))
        self.assertEqual(self.ask("Por que o céu é azul?")["answer"], "Resposta.")
        self.assertEqual(self.ui.get("/routines").json()["routines"], [])

    def test_conversation_knows_what_the_cameras_see(self):
        self.plan(label="seu pai")
        with patch.object(s.time, "time", lambda: self.now):
            for _ in range(2):
                self.see("sala", [LEFT])
            self.net.calls.clear()
            self.ask("Onde está meu pai?")
            sent = json.dumps([c[2] for c in self.net.calls], ensure_ascii=False)
            self.assertIn("Sala: 1 pessoa(s)", sent)
            self.assertIn("seu pai está agora em Sala", sent)
            self.net.calls.clear()
            self.ask("O que tem na sala?")
            self.assertIn("inline_data", json.dumps([c[2] for c in self.net.calls]))  # olhou pela câmera citada

    def test_model_cannot_promise_what_was_not_saved(self):
        self.text = "Pode deixar, vou te avisar se alguém aparecer."
        answer = self.ui.post("/ask", json=dict(question="me avisa se aparecer alguém na cozinha", talk=True, chat=True)).json()["answer"]
        self.assertIn("não guardei essa rotina", answer)
        self.text = "Rotina apagada."
        self.assertIn("Não mexi", self.ui.post("/ask", json=dict(question="sim", talk=True, chat=True)).json()["answer"])
        self.assertNotIn('""', json.dumps(routines.SCHEMA))  # o Gemini recusa opção vazia em enum

    # ── Celular ───────────────────────────────────────────────────────────

    def test_phone_receives_alerts(self):
        self.plan(wait=5)
        self.assertEqual(self.ui.post("/routines/phone", json=dict(phone="shell_command")).status_code, 422)
        self.ui.post("/routines/phone", json=dict(phone="mobile_app_ana"))
        rid = self.ui.get("/routines").json()["routines"][0]["id"]
        self.net.calls.clear()
        self.ui.post(f"/routines/{rid}/test")
        path, body = next((c[1], c[2]) for c in self.net.calls if "/notify/" in c[1])
        self.assertEqual((path, body["title"]), ("/api/services/notify/mobile_app_ana", "Domus"))
        self.assertIn("saiu", body["message"])
        a = self.ui.get("/alerts").json()[0]
        self.assertFalse(a["seen"])
        self.assertTrue(self.ui.post("/alerts/seen", json=dict(id=a["id"])).json()[0]["seen"])


if __name__ == "__main__":
    unittest.main()
