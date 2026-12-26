"""Ajudante do Domus no Windows, quando o Studio roda no WSL. Uso: python ponte_wsl.py IP PORTA...

- Leva o WSL até serviços que só escutam no próprio Windows, como o Ollama.
- Procura aparelhos na rede da casa, que o WSL não enxerga.
- Liga o Home Assistant do Docker quando a pessoa clica no painel. O comando é fixo.

IP é o endereço do Windows na rede interna do WSL. Só ela alcança o ajudante; a rede da casa não. DM_HELPER traz a chave combinada com o Studio.
"""

import asyncio
import hmac
import ipaddress
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio"))
import radar  # noqa: E402

KEY, PORT = os.environ.get("DM_HELPER", ""), 8790
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
house, busy, scanning = {"step": ""}, threading.Lock(), threading.Lock()


def docker(*args, timeout=30):
    try:
        return subprocess.run(["docker", *args], capture_output=True, timeout=timeout, creationflags=HIDDEN, cwd=ROOT).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def start_house():
    """Abre o Docker Desktop, se preciso, e liga só o Home Assistant."""
    try:
        if not docker("info"):
            house["step"] = "docker"
            app = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Docker/Docker/Docker Desktop.exe"
            if not app.is_file():
                house["step"] = "no_docker"
                return
            subprocess.Popen([str(app)], creationflags=HIDDEN)
            for _ in range(60):
                time.sleep(3)
                if docker("info"):
                    break
            else:
                house["step"] = "docker_failed"
                return
        house["step"] = "building"
        house["step"] = "waiting" if docker("compose", "-f", "studio/casa/compose.yaml", "up", "-d", "--build", timeout=1200) else "failed"
    finally:
        busy.release()


class Helper(BaseHTTPRequestHandler):
    def reply(self, code, data=None):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_request(self, routes):
        if not KEY or not hmac.compare_digest(self.headers.get("X-Domus", "").encode(), KEY.encode()):
            return self.reply(403)
        run = routes.get(self.path)
        return self.reply(200, run()) if run else self.reply(404)

    def scan(self):
        with scanning:
            return radar.scan(5)

    def start(self):
        if busy.acquire(blocking=False):
            house["step"] = "starting"
            threading.Thread(target=start_house, daemon=True).start()
        return house

    def do_GET(self):
        self.handle_request({"/scan": self.scan, "/house": lambda: house})

    def do_POST(self):
        self.handle_request({"/house/start": self.start})

    def log_message(self, *_):
        pass


async def copy(reader, writer):
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except OSError:
        pass
    finally:
        writer.close()


def door(port):
    async def serve(reader, writer):
        try:
            there = await asyncio.open_connection("127.0.0.1", port)
        except OSError:
            writer.close()
            return
        await asyncio.gather(copy(reader, there[1]), copy(there[0], writer))

    return serve


async def main(ip, ports):
    if not ipaddress.ip_address(ip).is_private or ipaddress.ip_address(ip).is_unspecified:
        raise SystemExit("Use o endereço interno do WSL.")
    if KEY:
        threading.Thread(target=ThreadingHTTPServer((ip, PORT), Helper).serve_forever, daemon=True).start()
    servers = [await asyncio.start_server(door(int(p)), ip, int(p)) for p in ports]
    await asyncio.gather(*(s.serve_forever() for s in servers))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2:]))
