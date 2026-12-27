"""Ponte para as Yoosee que recusam DESCRIBE com senha. A câmera é falsa e imita o defeito medido em duas reais (programa 37.0.14)."""

import asyncio
import socket
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from testkit import s

import yoosee
from models import Camera

FRAME = b"$\x00\x00\x05video"


class Fake:
    """Aceita SETUP só como primeiro pedido de vídeo da conexão. `common`: câmera sem o defeito, que nega SETUP sem DESCRIBE."""

    def __init__(self, common=False):
        self.door, self.common, self.said, self.open, self.most = socket.create_server(("127.0.0.1", 0)), common, [], 0, 0
        self.port = self.door.getsockname()[1]
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        while True:
            try:
                peer, _ = self.door.accept()
            except OSError:
                return
            threading.Thread(target=self.talk, args=(peer,), daemon=True).start()

    def talk(self, peer):
        self.open += 1
        self.most = max(self.most, self.open)
        wire = yoosee.Wire(peer)
        try:
            while True:
                wire.more()
                while piece := wire.take():
                    method = piece.split(b" ")[0].decode()
                    self.said.append(method + (" com senha" if b"Authorization" in piece else ""))
                    if method == "SETUP" and self.common:
                        peer.sendall(b"RTSP/1.0 400 Bad Request\r\n\r\n")
                    elif method == "SETUP":
                        peer.sendall(b"RTSP/1.0 200 OK\r\nCSeq: 2\r\nSession: abc;timeout=60\r\n\r\n")
                    elif method == "PLAY":
                        peer.sendall(FRAME + b"RTSP/1.0 200 OK\r\nCSeq: 3\r\n\r\n" + FRAME)  # a resposta vem no meio do vídeo
                    elif method == "TEARDOWN":
                        return
                    else:
                        peer.sendall(b"RTSP/1.0 200 OK\r\nCSeq: 1\r\n\r\n")
        except OSError:
            pass
        finally:
            self.open -= 1
            peer.close()


class Bridge(unittest.TestCase):
    def setUp(self):
        for p in (patch.object(yoosee, "REST", 0.2), patch.object(yoosee, "gates", {})):
            p.start()
            self.addCleanup(p.stop)

    def camera(self, **k):
        fake = Fake(**k)
        self.addCleanup(fake.door.close)
        return fake, SimpleNamespace(host="127.0.0.1", port=fake.port, username="admin", password="segredo", path="/onvif2")

    def test_goes_straight_to_the_video_and_frees_the_camera(self):
        fake, cam = self.camera()
        with yoosee.bridge(cam) as url:
            host, path = url.removeprefix("rtsp://").split("/", 1)
            self.assertTrue(host.startswith("127.0.0.1:"))
            self.assertNotIn("segredo", url)
            reader = socket.create_connection(("127.0.0.1", int(host.split(":")[1])), 3)
            reader.settimeout(3)
            wire = yoosee.Wire(reader)
            for i, method in enumerate(("OPTIONS", "DESCRIBE", "SETUP", "PLAY"), 1):
                reader.sendall(f"{method} {url} RTSP/1.0\r\nCSeq: {i}\r\n\r\n".encode())
                said = wire.reply()
                self.assertTrue(said.startswith("RTSP/1.0 200") and f"CSeq: {i}\r\n" in said, said)
                self.assertEqual("H264" in said, method == "DESCRIBE")
            got = []
            while len(got) < 2:
                got += [p] if (p := wire.take()) else wire.more() or []
            self.assertEqual(got, [FRAME, FRAME])  # só vídeo: a resposta da câmera no meio não passa
            reader.sendall(f"TEARDOWN {url} RTSP/1.0\r\nCSeq: 9\r\n\r\n".encode())
            wire.reply()
            reader.close()
        time.sleep(0.2)
        self.assertEqual(fake.said, ["OPTIONS", "SETUP", "PLAY", "TEARDOWN"])

    def test_one_connection_at_a_time_with_rest(self):
        fake, cam = self.camera()
        start, ends = time.monotonic(), []

        def use():
            camera = yoosee.Camera(cam)
            camera.start()
            time.sleep(0.05)
            camera.close()
            ends.append(time.monotonic() - start)

        jobs = [threading.Thread(target=use) for _ in range(3)]
        [j.start() for j in jobs]
        [j.join() for j in jobs]
        self.assertEqual((fake.most, len(ends)), (1, 3))
        self.assertGreater(max(ends), 0.4)

    def test_common_camera_uses_the_common_way(self):
        _, cam = self.camera(common=True)
        with yoosee.bridge(cam) as url:
            self.assertIsNone(url)

    def test_screen_talk_and_routines_share_the_connection(self):
        opened = []

        def views(cam, gap=0.0):
            opened.append(cam.id)
            while True:
                time.sleep(0.01)
                yield "imagem"

        cam = Camera(id="quintal", name="Quintal", kind="rtsp", host="192.168.0.5", username="admin", password="x", path="/onvif2")
        self.addCleanup(s.lives.clear)

        async def all_at_once():
            return await asyncio.gather(*[s.capture(cam) for _ in range(4)])

        with patch.object(s, "views", views):
            self.assertEqual([x[0] for x in asyncio.run(all_at_once())], ["imagem"] * 4)
            asyncio.run(all_at_once())
            self.assertEqual(opened, ["quintal"])
            s.lives["quintal"].wanted = -1e9
            time.sleep(0.1)


if __name__ == "__main__":
    unittest.main()
