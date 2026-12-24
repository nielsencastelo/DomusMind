"""Lambda da skill: falhas de HTTP, redirecionamento e registro sem segredo."""

import contextlib
import hashlib
import io
import json
import os
import threading
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from integrations import lambda_function as lam

ENV = dict(SKILL_ID="skill", ALLOWED_DEVICES=hashlib.sha256(b"echo").hexdigest(), CF_ID="cf-id", CF_SECRET="cf-seg",
           VOICE_TOKEN="tok-seg", VOICE_URL="https://example.invalid/voice")


def event(name, value=None, device="echo"):
    slots = {"pergunta": {"value": value}} if value else {}
    return {"context": {"System": {"device": {"deviceId": device}, "application": {"applicationId": "skill"}}},
            "request": {"type": "IntentRequest", "requestId": "mock-id", "intent": {"name": name, "slots": slots}}}


class Bridge(BaseHTTPRequestHandler):
    status, body, seen = 200, b'{"speech":"OK"}', []

    def do_POST(self):
        self.seen.append((self.path, json.loads(self.rfile.read(int(self.headers["content-length"])))))
        self.send_response(self.status)
        if self.status == 302:
            self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/outro")
        self.end_headers()
        self.wfile.write(self.body)

    do_GET = do_POST

    def log_message(self, *a):
        pass


class Skill(unittest.TestCase):
    def setUp(self):
        self.srv = HTTPServer(("127.0.0.1", 0), Bridge)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        Bridge.seen, real = [], urllib.request.Request
        # A Lambda só aceita https; o teste troca o endereço na criação do pedido.
        local = lambda url, **k: real(f"http://127.0.0.1:{self.srv.server_port}/voice", **k)
        for p in (patch.dict(os.environ, ENV), patch("urllib.request.Request", local)):
            p.start()
            self.addCleanup(p.stop)

    def run_skill(self, *a, status=200, body=b'{"speech":"OK"}'):
        Bridge.status, Bridge.body = status, body
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            r = lam.handler(event(*a), None)
        for secret in ("tok-seg", "cf-seg", "example.invalid"):
            self.assertNotIn(secret, out.getvalue() + json.dumps(r))
        return r["response"]

    def test_phrases(self):
        self.assertEqual(self.run_skill("CameraPerguntaIntent", "há uma cadeira")["outputSpeech"]["text"], "OK")
        self.run_skill("ResultadoIntent")
        self.run_skill("PerguntaIntent", "quanto é sete vezes oito")
        self.assertEqual(Bridge.seen[0][1]["request_id"], hashlib.sha256(b"mock-id").hexdigest())
        self.assertEqual([b["action"] for _, b in Bridge.seen], ["camera", "result", "ask"])
        self.assertTrue(self.run_skill("AMAZON.StopIntent")["shouldEndSession"])
        self.assertIn("não foi autorizado", self.run_skill("ResultadoIntent", None, "outro")["outputSpeech"]["text"])
        self.assertEqual(len(Bridge.seen), 3)

    def test_bad_answers(self):
        for status, body in ((500, b"x"), (200, b"<html>"), (200, b"[]"), (200, b"{}"), (200, b'{"speech":null}')):
            self.assertIn("Não obtive", self.run_skill("ResultadoIntent", status=status, body=body)["outputSpeech"]["text"])
        self.assertIn("não autorizou", self.run_skill("ResultadoIntent", status=403)["outputSpeech"]["text"])

    def test_redirect_is_not_followed(self):
        self.run_skill("ResultadoIntent", status=302)
        self.assertEqual([p for p, _ in Bridge.seen], ["/voice"])

    def test_model_has_no_room_names(self):
        model = json.loads(Path(__file__).with_name("integrations").joinpath("pt-BR.json").read_text(encoding="utf8"))
        samples = [x for i in model["interactionModel"]["languageModel"]["intents"] for x in i["samples"]]
        for word in ("entrada", "escritório"):
            self.assertFalse([x for x in samples if word in x])


if __name__ == "__main__":
    unittest.main()
