"""T02: atualização do settings.bin da 1.0, reversão e chave errada."""

import json
import tempfile
import unittest
from pathlib import Path

from cryptography.fernet import Fernet

import store

V1 = dict(
    host="192.168.0.9", port=554, channel=1, stream=2, username="u", password="segredo-cam",
    gemini="chave-g", ha_token="tok", entity="switch.x", text="ollama", vision="gemini",
    local="gemma3:4b", cloud="gemini-2.5-flash", allow_cloud=True, allow_voice=True,
    allow_camera=False, persona="Oi",
)


class Store(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.file = Path(self.dir.name) / "settings.bin"
        self.vault = Fernet(Fernet.generate_key())
        self.sealed = self.vault.encrypt(json.dumps(V1).encode())
        self.file.write_bytes(self.sealed)

    def test_migration_keeps_everything_and_rolls_back(self):
        c = store.load(self.file, self.vault)
        self.assertEqual({k: getattr(c, k) for k in V1}, V1)
        self.assertFalse(c.strict_local or c.allow_actions or c.terminals)
        backup = store.backup_path(self.file)
        self.assertEqual(backup.read_bytes(), self.sealed)  # byte a byte: serve à 1.0
        for f in (backup, self.file):
            self.assertNotIn(b"segredo-cam", f.read_bytes())
        self.assertEqual(store.load(self.file, self.vault), c)
        self.assertEqual(backup.read_bytes(), self.sealed)
        self.assertEqual(json.loads(self.vault.decrypt(backup.read_bytes())), V1)
        self.assertFalse(list(Path(self.dir.name).glob("*.tmp")))

    def test_second_migration_preserves_both_backups(self):
        store.load(self.file, self.vault)
        newer = self.vault.encrypt(json.dumps(dict(V1, persona="Nova")).encode())
        self.file.write_bytes(newer)
        self.assertEqual(store.load(self.file, self.vault).persona, "Nova")
        self.assertEqual(store.backup_path(self.file).read_bytes(), newer)
        self.assertEqual([f.read_bytes() for f in self.file.parent.glob("settings.v1.*.bak")], [self.sealed])

    def test_wrong_key_and_bad_data_change_nothing(self):
        with self.assertRaisesRegex(RuntimeError, "STORAGE_KEY"):
            store.load(self.file, Fernet(Fernet.generate_key()))
        self.assertEqual(self.file.read_bytes(), self.sealed)
        for bad in (dict(V1, port=0), dict(version=99)):
            sealed = self.vault.encrypt(json.dumps(bad).encode())
            self.file.write_bytes(sealed)
            with self.assertRaises(Exception):
                store.load(self.file, self.vault)
            self.assertEqual(self.file.read_bytes(), sealed)
        self.assertFalse(store.backup_path(self.file).exists())


if __name__ == "__main__":
    unittest.main()
