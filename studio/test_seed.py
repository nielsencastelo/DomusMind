"""Ponto de partida no .env e primeiro uso."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from testkit import config, reset, s

import seed
from models import Config

SALA = "Sala Interna | Sala | yoosee | 192.168.0.54 | admin | S#enh a$1"
PORTAO = "Portão | Garagem | Intelbras | 192.168.0.60 |  | abc"


class Seed(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.place, self.vault = Path(folder.name) / "seed.bin", Fernet(Fernet.generate_key())

    def plant(self, cfg, **env):
        new, warned, keep = seed.apply(cfg, env, self.place, self.vault, "gemini-x")
        keep()
        return new, warned

    def test_new_system_starts_ready(self):
        new, warned = self.plant(Config(), CAMERA_1=SALA, CAMERA_2=PORTAO, GEMINI_API_KEY="k" * 30, GEMINI_IMAGES="yes", CAMERA_X="lixo", PATH="/bin")
        self.assertEqual(warned, [])
        self.assertEqual([(c.id, c.name, c.room, c.host, c.username, c.password, c.path) for c in new.cameras], [
            ("sala-interna", "Sala Interna", "Sala", "192.168.0.54", "admin", "S#enh a$1", "/onvif2"),
            ("portao", "Portão", "Garagem", "192.168.0.60", "admin", "abc", "/cam/realmonitor?channel=1&subtype=1")])
        self.assertEqual((new.gemini, new.text, new.vision, new.speech, new.cloud, new.allow_cloud), ("k" * 30, "gemini", "gemini", "gemini", "gemini-x", True))
        self.assertNotIn(b"192.168", self.place.read_bytes())

    def test_images_need_an_explicit_yes(self):
        new, _ = self.plant(Config(), GEMINI_API_KEY="k" * 30)
        self.assertEqual((new.text, new.vision, new.allow_cloud), ("gemini", "ollama", False))

    def test_panel_wins_until_the_line_changes(self):
        new, _ = self.plant(Config(), CAMERA_1=SALA, CAMERA_2=PORTAO)
        fewer = new.model_copy(update=dict(cameras=new.cameras[:1]))
        self.assertEqual(self.plant(fewer, CAMERA_1=SALA, CAMERA_2=PORTAO)[0], fewer)  # apagada no painel não volta
        moved, _ = self.plant(fewer, CAMERA_1=SALA.replace(".54", ".99"), CAMERA_2=PORTAO)
        self.assertEqual([(c.id, c.host) for c in moved.cameras], [("sala-interna", "192.168.0.99")])

    def test_existing_registry_is_kept(self):
        old = Config(host="192.168.0.60", username="u", password="p", path="/cam/realmonitor?channel=1&subtype=1", gemini="minha", text="ollama")
        new, _ = self.plant(old, CAMERA_1=PORTAO, GEMINI_API_KEY="k" * 30, GEMINI_IMAGES="yes")
        self.assertEqual(new, old)

    def test_bad_lines_are_explained_without_the_content(self):
        bad = dict(CAMERA_1="só isso", CAMERA_2=SALA.replace("yoosee", "marcax"), CAMERA_3=SALA.replace("192.168.0.54", "8.8.8.8"), CAMERA_4=SALA.replace("S#enh a$1", ""), CAMERA_5="A | B | outra | 192.168.0.7 | u | segredo | sem barra")
        new, warned = self.plant(Config(), **bad)
        self.assertEqual((new, len(warned)), (Config(), 5))
        self.assertFalse([w for w in warned if "S#enh" in w or "8.8" in w or "segredo" in w])
        self.assertEqual(self.plant(Config(), **bad)[1], warned)  # continua avisando até corrigir

    def test_template_file_is_created_once_and_starts_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "setup_studio.py"
            script.write_bytes((s.ROOT / "setup_studio.py").read_bytes())
            run = lambda: subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
            run()
            first = (Path(folder) / ".env").read_bytes()
            run()
            self.assertEqual((Path(folder) / ".env").read_bytes(), first)
            self.assertEqual((first.count(b"\nDB_PASSWORD="), first.count(b"#CAMERA_1="), first.count(b"\nCAMERA_")), (1, 1, 0))


class FirstUse(unittest.TestCase):
    def test_steps_are_asked_until_done(self):
        ui = TestClient(s.app, headers={"Authorization": "Bearer " + os.environ["ADMIN_TOKEN"]})
        reset(Config())
        self.addCleanup(reset, config())
        for f in (s.SETUP_FILE, s.FILE):
            f.unlink(missing_ok=True)
            self.addCleanup(f.unlink, missing_ok=True)
        setup = lambda: ui.get("/registry").json()["setup"]
        self.assertEqual(setup(), dict(ai=False, camera=False))
        self.assertEqual(ui.post("/settings", json={}).status_code, 200)  # aceitou o modelo padrão
        self.assertEqual(setup(), dict(ai=True, camera=False))
        ui.post("/setup/webcam")
        self.assertEqual(setup(), dict(ai=True, camera=True))
        self.assertIn("yoosee", ui.get("/registry").json()["brands"])


if __name__ == "__main__":
    unittest.main()
