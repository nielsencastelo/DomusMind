"""HA real (pytest-homeassistant-custom-component) falando por HTTP com o Studio real.

O Studio roda em outro processo, com câmeras sintéticas e um Ollama simulado.
"""

import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

import pytest
import pytest_socket

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests" / "compat" / "echo_dot_assist")]
OFFICE, KITCHEN = "1" * 32, "2" * 32
TOKEN = "c" * 40


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="session")
def studio():
    """Endereço da ponte. STUDIO_PYTHON aponta para o ambiente com studio/requirements.txt."""
    python = os.environ.get("STUDIO_PYTHON")
    if not python or not shutil.which(python):
        pytest.skip("Defina STUDIO_PYTHON com o Python do ambiente do Studio.")
    pytest_socket.enable_socket()  # só o soquete local; o plugin segue barrando outros hosts
    port = free_port()
    with tempfile.TemporaryDirectory() as home:
        proc = subprocess.Popen(
            [python, "-B", str(ROOT / "tests" / "ha" / "studio_process.py"), str(port)],
            env={"PATH": os.environ["PATH"], "DM_HOME": home, "HOME": home},
        )
        try:
            for _ in range(100):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/control/reset", timeout=1)
                    break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Studio de teste não iniciou")
            yield f"http://127.0.0.1:{port}"
        finally:
            proc.terminate()
            proc.wait(10)


@pytest.fixture(autouse=True)
def prepare(enable_custom_integrations, socket_enabled):
    """Libera custom_components e o soquete local."""


@pytest.fixture
def control(studio, socket_enabled):
    """Ações sobre o Studio de teste: control('reset'), control('calls')..."""
    import json

    def call(path):
        with urllib.request.urlopen(f"{studio}/control/{path}", timeout=5) as resp:
            return json.load(resp)

    call("reset")
    return call
