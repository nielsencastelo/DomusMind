"""PostgreSQL temporário com o esquema das migrações, para testes que dependem do banco real."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import platformdirs

# O pgserver só guarda ali um arquivo de trava. Pasta própria: a padrão é recusada na rede isolada, onde o dono de /tmp não aparece.
_runtime = tempfile.TemporaryDirectory(prefix="dmrun")
platformdirs.user_runtime_path = lambda *_, **__: Path(_runtime.name)
import pgserver  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class Postgres:
    def __init__(self, revision="head"):
        self.folder = tempfile.mkdtemp(prefix="dmpg")
        self.server = pgserver.get_server(self.folder, cleanup_mode="stop")
        self.url = f"postgresql+asyncpg://postgres@/postgres?host={self.folder}"
        self.alembic("upgrade", revision)

    def alembic(self, *args):
        r = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=ROOT, text=True, capture_output=True,
                           env=dict(os.environ, DATABASE_URL=self.url))
        if r.returncode:
            raise AssertionError(r.stderr[-1500:])

    def close(self):
        self.server.cleanup()
        shutil.rmtree(self.folder, ignore_errors=True)
