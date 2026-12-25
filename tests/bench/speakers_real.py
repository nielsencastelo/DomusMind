"""Fluxo completo pelo HTTP do painel com o modelo real de voz. Uso: python tests/bench/speakers_real.py PASTA (a mesma de bench_speakers.py)

Precisa do ambiente do Studio, do modelo (python studio/speakers.py), pyarrow e soundfile.
"""

import base64
import io
import socket
import sys
import time
import wave
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
from testkit import config, reset, s
from fastapi.testclient import TestClient

NAMES = ["Ana", "Bia", "Caio", "Davi", "Eva", "Fabio", "Gil", "Hugo", "Iara", "Joana"]
groups = defaultdict(list)
for part in ("dev", "test"):
    table = pq.read_table(Path(sys.argv[1]) / f"{part}.parquet", columns=["audio", "speaker_id"])
    for i, who in enumerate(table["speaker_id"].to_pylist()):
        if len(groups[who]) < 13:
            groups[who].append(table["audio"][i]["bytes"].as_py())


def wav(raw, seconds):
    sound, _ = sf.read(io.BytesIO(raw), dtype="float32")
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(16000)
        f.writeframes((sound[: seconds * 16000] * 32767).astype(np.int16).tobytes())
    return base64.b64encode(out.getvalue()).decode()


def blocked(*_a, **_k):
    raise AssertionError("tentou sair para a rede")


reset(config())
socket.getaddrinfo = blocked
ui = TestClient(s.app, headers={"Authorization": "Bearer " + s.ADMIN})
assert ui.post("/speakers/settings", json=dict(enabled=True)).json()["enabled"]
people = list(groups.values())
known, strangers = people[:10], people[10:20]
for name, clips in zip(NAMES, known):
    r = ui.post("/speakers/people", json=dict(name=name, consent=True, audios=[wav(c, 9) for c in clips[:3]]))
    assert r.status_code == 200, (name, r.text)
right = wrong = missed = 0
times = []
for name, clips in zip(NAMES, known):
    for clip in clips[3:]:
        body = dict(audio=wav(clip, 4))
        start = time.perf_counter()
        person = ui.post("/speakers/identify", json=body).json()["person"]
        times.append((time.perf_counter() - start) * 1000)
        right, missed, wrong = right + bool(person and person["name"] == name), missed + (not person), wrong + bool(person and person["name"] != name)
fooled = [ui.post("/speakers/identify", json=dict(audio=wav(c, 4))).json()["person"] for clips in strangers for c in clips]
print(f"{len(known)} pessoas cadastradas; {right} certas, {missed} não reconhecidas, {wrong} trocadas")
print(f"{len(strangers)} desconhecidos, {len(fooled)} frases: {sum(map(bool, fooled))} confundidas")
print(f"mediana {np.median(times):.0f} ms, p95 {np.percentile(times, 95):.0f} ms por pedido; nenhuma saída de rede")
