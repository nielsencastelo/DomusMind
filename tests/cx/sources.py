"""Loopback-only upstream fixtures. No Platform routes, credentials or actuation."""
from collections import Counter
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Thread
import time
from urllib.parse import urlsplit

import cv2
import numpy as np


class Sources:
    def __init__(self):
        self.delay = {}
        self.offline = set()
        self.calls = Counter()
        self.events = []
        self.writes = []
        self.states = {"light.demo": "off"}
        self.sentence = "Cenário de teste."
        image = np.zeros((180, 320, 3), dtype=np.uint8)
        cv2.rectangle(image, (40, 70), (180, 140), (0, 160, 220), -1)
        self.frame = cv2.imencode(".jpg", image)[1].tobytes()

    def emit(self, event, *, copies=1):
        # Preserve duplicates and revisions. Only the application should deduplicate.
        self.events.extend(dict(event) for _ in range(copies))

    def route(self, method, path):
        self.calls[method, path] += 1
        if path.startswith("/api/services/"):
            self.writes.append(path)
            return 403, {"error": "test_readonly"}
        time.sleep(self.delay.get(path, 0))
        if path in self.offline:
            return 503, {"error": "unavailable"}
        if method == "GET":
            if path == "/api/events":
                return 200, self.events
            if path == "/camera.jpg":
                return 200, self.frame
            if path == "/api/":
                return 200, {"message": "API running."}
            if path == "/api/states":
                return 200, [dict(entity_id=k, state=v) for k, v in self.states.items()]
            if path.startswith("/api/states/"):
                entity = path.split("/")[-1]
                if entity in self.states:
                    return 200, {"entity_id": entity, "state": self.states[entity]}
            if path == "/api/tags":
                return 200, {"models": [{"name": "demo", "capabilities": ["completion", "vision"]}]}
        if method == "POST":
            if path == "/api/show":
                return 200, {"capabilities": ["completion", "vision"]}
            if path == "/api/chat":
                return 200, {"message": {"role": "assistant", "content": self.sentence}, "done": True}
            if path == "/api/generate":
                return 200, {"response": self.sentence, "done": True}
        return 404, {"error": "unknown"}

    @contextmanager
    def serve(self):
        sources = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                status, value = sources.route(self.command, urlsplit(self.path).path)
                binary = isinstance(value, bytes)
                data = value if binary else json.dumps(value).encode()
                self.send_response(status)
                self.send_header("Content-Type", "image/jpeg" if binary else "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                try:
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            do_POST = do_GET

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
            thread.start()
            try:
                yield f"http://127.0.0.1:{server.server_port}"
            finally:
                server.shutdown()
                thread.join()
