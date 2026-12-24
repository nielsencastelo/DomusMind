"""Run on the host. Never sends the voice secret to an external address."""

import hashlib, sys, json, urllib.request, urllib.error
from pathlib import Path

config = dict(
    line.split("=", 1)
    for line in Path(__file__).with_name(".env").read_text().splitlines()
    if "=" in line
)
mode = sys.argv[1] if len(sys.argv) > 1 else "ask"
if mode not in ["ask", "camera", "result"]:
    raise SystemExit("ask | camera | result")
q = " ".join(sys.argv[2:]) or ("Quanto é sete vezes oito?" if mode == "ask" else "")
body = dict(
    device=hashlib.sha256(b"local-dm-test").hexdigest(), action=mode, question=q
)
req = urllib.request.Request(
    "http://127.0.0.1:8011/voice",
    data=json.dumps(body).encode(),
    headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + config["VOICE_TOKEN"],
    },
)
try:
    with urllib.request.urlopen(req, timeout=8) as r:
        print(json.load(r)["speech"])
except urllib.error.HTTPError as e:
    print(e.code, e.read().decode())
    sys.exit(1)
