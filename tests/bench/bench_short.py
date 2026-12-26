"""Falas curtas: a voz é de quem está cadastrado ou de um estranho? Base das notas OBEY e MAYBE de studio/speakers.py. Nada sai da máquina.

Uso: python tests/bench/bench_short.py PASTA    com dev.parquet e test.parquet de português do Multilingual LibriSpeech (CC BY 4.0).
Precisa de onnxruntime, pyarrow e soundfile.
"""

import io
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
import faces
import speakers

RATE, rng = speakers.RATE, np.random.default_rng(1)
people = defaultdict(list)
for name in ("dev", "test"):
    table = pq.read_table(Path(sys.argv[1]) / f"{name}.parquet", columns=["audio", "speaker_id"])
    for sound, who in zip(table["audio"], table["speaker_id"].to_pylist()):
        if len(people[who]) < 8:
            people[who].append(speakers.speech(sf.read(io.BytesIO(sound["bytes"].as_py()), dtype="float32")[0]))
people = {k: v for k, v in people.items() if len(v) >= 5}
engine = speakers.Engine(faces.FOLDER)
book = {k: [engine.vector(x[: 5 * RATE]) for x in v[:3]] for k, v in people.items()}


def noisy(x):
    noise = np.convolve(rng.standard_normal(len(x) + 8), np.ones(8) / 8, "valid")[: len(x)]
    return (x + noise * np.sqrt(np.mean(x**2) / np.mean(noise**2) / 10**1.5)).astype(np.float32)


print(len(people), "pessoas; 15 dB no caso com ruído")
for seconds in (0.6, 0.9, 1.2, 1.5, 2.5):
    for noise in (False, True):
        own, other = [], []
        for who, talks in people.items():
            for x in talks[3:]:
                at, n = int(rng.integers(0, max(1, len(x) - int(seconds * RATE)))), int(seconds * RATE)
                v = engine.vector(noisy(x[at : at + n]) if noise else x[at : at + n])
                for k, known in book.items():
                    (own if k == who else other).append(max(float(v @ z) for z in known))
        own, other = np.array(own), np.array(other)
        print(f"{seconds} s {'ruído' if noise else 'limpo'}: " + " | ".join(f"{t}: recusa o dono {100 * (own < t).mean():.0f}%, aceita outro {100 * (other >= t).mean():.1f}%" for t in (speakers.MAYBE, speakers.OBEY, speakers.THRESHOLD)))
