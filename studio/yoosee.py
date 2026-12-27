"""Vídeo de câmeras Yoosee (Gwell) cujo programa interno tem um defeito: recusam com 400 todo DESCRIBE que leva senha, certa ou errada,
e derrubam a conexão depois do 401. Por isso VLC, ffmpeg e OpenCV não abrem. Elas aceitam ir direto a SETUP e PLAY.

A ponte faz esse pedido e se apresenta ao OpenCV, só neste computador, como uma câmera RTSP comum. O vídeo passa sem ser guardado nem alterado."""

import hashlib
import re
import secrets
import select
import socket
import threading
import time
from contextlib import contextmanager

ALIVE = 20  # segundos entre sinais de vida; a câmera encerra a sessão após 60
REST = 3  # segundos de descanso entre duas conexões: antes disso ela aceita e não responde
gates = {}  # endereço → uma conexão por vez


class Gate:
    def __init__(self):
        self.lock, self.free = threading.Lock(), 0.0

    def enter(self):
        if not self.lock.acquire(timeout=8):
            raise OSError("a câmera está ocupada")
        time.sleep(max(0.0, self.free + REST - time.monotonic()))

    def leave(self):
        self.free = time.monotonic()
        self.lock.release()


def digest(cam, method, url, realm, nonce):
    md5 = lambda text: hashlib.md5(text.encode()).hexdigest()  # o método é o do padrão RTSP
    answer = md5(f"{md5(f'{cam.username}:{realm}:{cam.password}')}:{nonce}:{md5(f'{method}:{url}')}")
    return f'Authorization: Digest username="{cam.username}", realm="{realm}", nonce="{nonce}", uri="{url}", response="{answer}"\r\n'


class Wire:
    """Uma conexão RTSP lida aos pedaços: ora uma mensagem de texto, ora um pacote de vídeo ($, canal, tamanho)."""

    def __init__(self, sock):
        self.sock, self.data = sock, b""

    def take(self):
        """O próximo pedaço completo já recebido, ou b""."""
        if self.data[:1] == b"$":
            size = 4 + int.from_bytes(self.data[2:4], "big") if len(self.data) >= 4 else 1 << 20
        else:
            end = self.data.find(b"\r\n\r\n")
            size = end + 4 if end >= 0 else 1 << 20
            if end >= 0 and (body := re.search(rb"(?i)content-length: *(\d+)", self.data[:end])):
                size += int(body[1])
        if len(self.data) < size:
            if len(self.data) > 1 << 19:
                raise OSError("resposta sem fim")
            return b""
        piece, self.data = self.data[:size], self.data[size:]
        return piece

    def more(self):
        got = self.sock.recv(65536)
        if not got:
            raise OSError("conexão encerrada")
        self.data += got

    def reply(self):
        while True:
            while piece := self.take():
                if piece[:1] != b"$":
                    return piece.decode("latin1")
            self.more()


class Camera:
    def __init__(self, cam):
        self.cam, self.count, self.extra, self.sign = cam, 0, "", None
        self.base = f"rtsp://{cam.host}:{cam.port}{cam.path}"
        self.gate = gates.setdefault((cam.host, cam.port), Gate())
        self.gate.enter()
        try:
            self.sock = socket.create_connection((cam.host, cam.port), 3)
        except OSError:
            self.gate.leave()
            raise
        self.sock.settimeout(4)
        self.wire = Wire(self.sock)

    def send(self, method, url, more=""):
        self.count += 1
        signed = digest(self.cam, method, url, *self.sign) if self.sign else ""
        self.sock.sendall(f"{method} {url} RTSP/1.0\r\nCSeq: {self.count}\r\n{signed}{more}{self.extra}\r\n".encode())

    def ask(self, *a):
        self.send(*a)
        return self.wire.reply()

    def start(self):
        """True se a câmera aceitou mandar o vídeo sem passar pelo DESCRIBE."""
        self.ask("OPTIONS", self.base)
        setup = ("SETUP", self.base + "/track1", "Transport: RTP/AVP/TCP;unicast;interleaved=0-1\r\n")
        said = self.ask(*setup)
        if " 401 " in said[:14] and (asked := re.search(r'realm="([^"]*)", *nonce="([^"]*)"', said)):
            self.sign = asked.groups()
            said = self.ask(*setup)
        session = re.search(r"(?i)session: *([^;\r\s]+)", said)
        if " 200 " not in said[:14] or not session:
            return False
        self.extra = f"Session: {session[1]}\r\n"
        self.send("PLAY", self.base, "Range: npt=0.000-\r\n")  # a resposta pode vir no meio do vídeo
        return True

    def close(self):
        try:
            if self.extra:
                self.send("TEARDOWN", self.base)  # sem isto, a câmera segura a vaga e recusa a próxima conexão
        except OSError:
            pass
        self.sock.close()
        self.gate.leave()


SDP = "v=0\r\no=- 0 0 IN IP4 127.0.0.1\r\ns=domus\r\nt=0 0\r\nm=video 0 RTP/AVP 96\r\na=rtpmap:96 H264/90000\r\na=fmtp:96 packetization-mode=1\r\na=control:track1\r\n"


def answer(piece):
    """Resposta da ponte ao leitor de vídeo."""
    text = piece.decode("latin1")
    method, number = text.split(" ")[0], re.search(r"(?i)cseq: *(\d+)", text)
    head, body = {
        "OPTIONS": ("Public: OPTIONS, DESCRIBE, SETUP, PLAY, TEARDOWN, GET_PARAMETER\r\n", ""),
        "DESCRIBE": (f"Content-Type: application/sdp\r\nContent-Length: {len(SDP)}\r\n", SDP),
        "SETUP": ("Transport: RTP/AVP/TCP;unicast;interleaved=0-1\r\n", ""),
    }.get(method, ("", ""))
    return method, f"RTSP/1.0 200 OK\r\nCSeq: {number[1] if number else 0}\r\nSession: domus\r\n{head}\r\n{body}".encode()


def serve(door, path, camera, stop):
    """Atende um leitor só. Ao fim, solta a câmera."""
    reader = None
    try:
        door.settimeout(5)
        reader, _ = door.accept()
        reader.settimeout(5)
        asks, playing, alive = Wire(reader), False, time.monotonic()
        while not stop.is_set():
            ready = select.select([reader, camera.sock], [], [], 1)[0]
            if reader in ready:
                asks.more()
                while piece := asks.take():
                    if piece[:1] == b"$":
                        continue  # relatório de recepção do leitor: a câmera não usa
                    if path.encode() not in piece.split(b"\r\n")[0]:
                        return
                    method, said = answer(piece)
                    reader.sendall(said)
                    playing = playing or method == "PLAY"
                    if method == "TEARDOWN":
                        return
            if camera.sock in ready:
                camera.wire.more()
            while playing and (piece := camera.wire.take()):  # antes do PLAY, o começo do vídeo espera: é ele que traz o quadro completo
                if piece[:1] == b"$":
                    reader.sendall(piece)
            if time.monotonic() - alive > ALIVE:
                alive = time.monotonic()
                camera.send("OPTIONS", camera.base)
    except OSError:
        pass
    finally:
        camera.close()
        door.close()
        if reader:
            reader.close()


@contextmanager
def bridge(cam):
    """Endereço local do vídeo, ou None se esta câmera não aceita o pedido direto. Levanta OSError se ela não responde."""
    camera = Camera(cam)
    try:
        ready = camera.start()
    except OSError:
        camera.close()
        raise
    if not ready:
        camera.close()
        yield None
        return
    door, stop, path = socket.create_server(("127.0.0.1", 0)), threading.Event(), "/" + secrets.token_urlsafe(16)
    threading.Thread(target=serve, args=(door, path, camera, stop), daemon=True, name="yoosee").start()
    try:
        yield f"rtsp://127.0.0.1:{door.getsockname()[1]}{path}"
    finally:
        stop.set()
