"""Mede a ponte v2 com o Ollama real e câmera sintética. Nada sai da máquina.

Uso: bench_bridge.py <modelo> [n] [segundos por cenário]
Requer o Studio iniciado com ADMIN_TOKEN e ASSIST_TOKEN no ambiente; ele fica com um terminal simulado "bench".
"""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

if os.getenv("DM_DISPOSABLE_BENCH") != "1":
    raise SystemExit("Use um Studio descartável. Este teste substitui configurações. Defina DM_DISPOSABLE_BENCH=1.")

model, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 30
limit = float(sys.argv[3]) if len(sys.argv) > 3 else 25


def call(port, path, token, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode() if body else None,
                                 {"Authorization": "Bearer " + os.environ[token], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


admin = lambda path, body: call(8787, path, "ADMIN_TOKEN", body)
call(8787, "/settings", "ADMIN_TOKEN", dict(local=model, allow_voice=True, allow_camera=True, strict_local=True, memory_turns=0))
admin("/cameras", dict(id="bench", name="Bancada", kind="synthetic"))
print(admin("/terminals", dict(id="bench", name="Bancada", kind="simulated", camera=True, cameras=["bench"])).get("detail", ""))


def vram():
    try:
        return subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
    except OSError:
        return "?"


run = str(time.time())
for name, q, want in (("texto", "Quanto é sete vezes oito?", ("56", "cinquenta e seis")), ("visao", "Na câmera, há uma caixa sobre a mesa?", ("sim", "há uma caixa", "vejo uma caixa", "parece haver uma caixa"))):
    times, good, bad, first, end = [], 0, [], None, time.monotonic() + limit
    for i in range(n + 1):
        start = time.monotonic()
        r = call(8011, "/v2/voice", "ASSIST_TOKEN", dict(request_id=f"{run}{name}{i}", conversation_id="b", terminal_id="bench", question=q, wait=25))
        took = round((time.monotonic() - start) * 1000)
        if first is None:
            first = took
        else:
            times.append(took)
        if r.get("state") == "completed" and any(w in r["speech"].lower() for w in want) and "não" not in r["speech"].lower().split(".")[0]:
            good += 1
        else:
            bad.append(r.get("speech", str(r))[:120])
        if time.monotonic() > end:
            break
    times.sort()
    print(json.dumps(dict(modelo=model, cenario=name, primeira_ms=first, n=len(times), p50=times[len(times) // 2], p95=times[int(len(times) * .95)] if len(times) >= 20 else None,
                          acertos=f"{good}/{len(times) + 1}", vram=vram(), exemplo=r.get("speech", "")[:140], falhas=bad[:2]), ensure_ascii=False))
