"""Cadastros no PostgreSQL: câmeras, chaves, rostos, vozes, rotinas e escolhas. Cada gaveta é uma linha da tabela settings.

O que era cifrado em arquivo continua cifrado no banco, com a STORAGE_KEY. A gaveta imita um Path, e por isso store, faces, routines
e os outros não sabem onde gravam. A leitura vem da memória: há um processo só."""

import logging
import time

from faces import Problem

NAMES = ("settings.bin", "settings.v1.bak", "faces.bin", "speakers.bin", "routines.bin", "local.json", "web.json", "guard.json", "ha.json", "usage.json", "seed.bin", "setup.json")
OLD = "antes-do-banco"  # pasta com os arquivos de antes, guardados depois da mudança
TABLE = "CREATE TABLE IF NOT EXISTS settings (name text PRIMARY KEY, body bytea NOT NULL, updated timestamptz NOT NULL DEFAULT now())"
PUT = "INSERT INTO settings (name, body) VALUES (%s, %s) ON CONFLICT (name) DO UPDATE SET body=excluded.body, updated=now()"
log = logging.getLogger("domus")


class Drawer:
    def __init__(self, cabinet, name):
        self.cabinet, self.name = cabinet, name

    def exists(self):
        return self.name in self.cabinet.rows

    def read_bytes(self):
        if not self.exists():
            raise FileNotFoundError(self.name)
        return self.cabinet.rows[self.name]

    def read_text(self, encoding="utf8"):
        return self.read_bytes().decode(encoding)

    def put(self, data):
        self.cabinet.bank.run(lambda c: c.execute(PUT, (self.name, data)))
        self.cabinet.rows[self.name] = bytes(data)

    def unlink(self, missing_ok=False):
        if not self.exists() and not missing_ok:
            raise FileNotFoundError(self.name)
        self.cabinet.bank.run(lambda c: c.execute("DELETE FROM settings WHERE name=%s", (self.name,)))
        self.cabinet.rows.pop(self.name, None)
        (self.cabinet.folder / OLD / self.name).unlink(missing_ok=True)  # quem apaga os rostos apaga também a cópia antiga

    def with_name(self, name):
        return Drawer(self.cabinet, name)


class Cabinet:
    def __init__(self, bank, folder):
        self.bank, self.folder, self.rows = bank, folder, {}

    def open(self, patience=90):
        """Espera o banco, lê tudo e, na primeira vez, traz os arquivos de antes. Sem banco, não abre: começar vazio faria parecer que tudo sumiu."""
        end = time.monotonic() + patience
        while True:
            try:
                self.bank.run(lambda c: c.execute(TABLE))
                break
            except Problem:
                if time.monotonic() > end:
                    raise SystemExit("O banco do Domus não respondeu. Abra o Docker Desktop, espere ficar pronto e ligue o Domus de novo.") from None
                self.bank.wait = 0.0
                time.sleep(1)
        self.rows = self.read()
        if not self.rows:
            self.bring()
        return self

    def read(self):
        return {n: bytes(b) for n, b in self.bank.run(lambda c: c.execute("SELECT name, body FROM settings").fetchall())}

    def bring(self):
        """Arquivos → banco, tudo ou nada. Só depois de conferir é que eles saem do lugar, e vão para uma pasta ao lado."""
        found = {n: (self.folder / n).read_bytes() for n in NAMES if (self.folder / n).is_file()}
        if not found:
            return
        self.bank.run(lambda c: c.executemany(PUT, list(found.items())))
        self.rows = self.read()
        if self.rows != found:
            raise RuntimeError("A cópia dos cadastros para o banco não conferiu. Os arquivos continuam no lugar.")
        (self.folder / OLD).mkdir(mode=0o700, exist_ok=True)
        for n in found:
            (self.folder / n).replace(self.folder / OLD / n)
        log.warning("Cadastros levados para o banco: %d. Os arquivos antigos estão em %s.", len(found), OLD)

    def drawer(self, name):
        return Drawer(self, name)
