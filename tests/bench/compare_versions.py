"""Compara duas versões do Studio pelo mesmo POST /ask, com imagem fixa e Ollama local.

Uso: compare_versions.py <rótulo> <modelo> <imagem.jpg> [n] [segundos por cenário]
"""

import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

if os.getenv("DM_DISPOSABLE_BENCH") != "1":
    raise SystemExit("Use um Studio descartável. Este teste substitui configurações. Defina DM_DISPOSABLE_BENCH=1.")

label, model, picture = sys.argv[1:4]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 30
limit = float(sys.argv[5]) if len(sys.argv) > 5 else 20


def call(path, body):
    req = urllib.request.Request("http://127.0.0.1:8787" + path, json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + os.environ["ADMIN_TOKEN"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


call("/settings", dict(local=model))
image = base64.b64encode(open(picture, "rb").read()).decode()
for name, body in (("texto", dict(question="Explique em uma frase por que o céu é azul.")),
                   ("imagem", dict(question="O que há sobre a mesa?", image=image))):
    call("/ask", body)
    times, ok, error, end = [], 0, "", time.monotonic() + limit
    while len(times) < n and time.monotonic() < end:
        call("/clear", {})
        start = time.monotonic()
        status, r = call("/ask", body)
        times.append(round((time.monotonic() - start) * 1000))
        ok += status == 200
        error = error or (r.get("detail", "") if status != 200 else "")
    times.sort()
    print(json.dumps(dict(versao=label, modelo=model, cenario=name, n=len(times), sucesso=f"{ok}/{len(times)}", p50=times[len(times) // 2],
                          p95=times[int(len(times) * .95)] if len(times) >= 20 else None, erro=error), ensure_ascii=False))
