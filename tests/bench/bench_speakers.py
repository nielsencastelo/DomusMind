"""Mede o reconhecimento de voz com fala pública em português. Nada sai da máquina e nenhum áudio é copiado.

Uso: python tests/bench/bench_speakers.py PASTA [modelo.onnx]
PASTA tem os .parquet de português do Multilingual LibriSpeech (CC BY 4.0): dev, test e 9_hours.
Precisa de onnxruntime, pyarrow e soundfile. Pessoas cadastradas com 3 trechos de 5 s; consultas de 1 a 5 s.
"""

import io
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
import speakers

PER_PERSON, SEED = 6, 7
folder = Path(sys.argv[1])
rng = np.random.default_rng(SEED)
people = defaultdict(lambda: defaultdict(list))
for file in sorted(folder.glob("*.parquet")):
    table = pq.read_table(file, columns=["audio", "speaker_id", "chapter_id"])
    sounds, whos, parts = table["audio"].combine_chunks(), table["speaker_id"].to_pylist(), table["chapter_id"].to_pylist()
    if hasattr(sounds, "chunk"):
        sounds = sounds.chunk(0)
    for i in rng.permutation(table.num_rows):
        who, chapter = str(whos[i]), str(parts[i])
        if sum(map(len, people[who].values())) < 60 and len(people[who][chapter]) < PER_PERSON + 3:
            people[who][chapter].append(sounds[int(i)]["bytes"].as_py())

engine = speakers.Engine(folder)
if len(sys.argv) > 2:
    import onnxruntime

    engine.net = onnxruntime.InferenceSession(str(folder / sys.argv[2]), providers=["CPUExecutionProvider"])


def talk(raw):
    sound, rate = sf.read(io.BytesIO(raw), dtype="float32")
    assert rate == speakers.RATE
    return speakers.speech(sound)


def noisy(x, db):
    noise = np.convolve(rng.standard_normal(len(x) + 8), np.ones(8) / 8, "valid")[: len(x)]
    return (x + noise * np.sqrt(np.mean(x**2) / np.mean(noise**2) / 10 ** (db / 10))).astype(np.float32)


book, asks, cost, crossed = {}, defaultdict(list), [], 0
for who, chapters in people.items():
    order = sorted(chapters.values(), key=len, reverse=True)
    enroll, rest = order[0][:3], order[1] if len(order) > 1 and len(order[1]) >= 3 else order[0][3:]
    crossed += rest is not order[0] and len(order) > 1 and rest is order[1]
    enroll = [t[: 5 * speakers.RATE] for t in map(talk, enroll)]
    if len(enroll) < 3 or not rest:
        continue
    book[who] = np.stack([engine.vector(e) for e in enroll])
    for raw in rest[:PER_PERSON]:
        t = talk(raw)
        for seconds in (1, 1.5, 2, 3, 5):
            if len(t) >= 5 * speakers.RATE:
                clip = t[: int(seconds * speakers.RATE)]
                start = time.perf_counter()
                asks[f"{seconds} s"].append((who, engine.vector(clip)))
                cost.append((time.perf_counter() - start) * 1000)
                if seconds == 3:
                    asks["3 s, ruído 10 dB"].append((who, engine.vector(noisy(clip, 10))))

print(f"{len(book)} pessoas, {crossed} com consulta de outro capítulo; {np.median(cost):.0f} ms por consulta (p95 {np.percentile(cost, 95):.0f})")
same_book = [float(a @ b) for v in book.values() for i, a in enumerate(v) for b in v[:i]]
print("amostras do mesmo cadastro: mínimo %.2f, p5 %.2f" % (min(same_book), np.percentile(same_book, 5)))
names = list(book)
for label, found in asks.items():
    score = np.array([[np.max(book[n] @ v) for n in names] for _, v in found])
    own = np.array([names.index(w) for w, _ in found])
    rows = np.arange(len(found))
    mine, others = score[rows, own], score.copy()
    others[rows, own] = -1
    pairs = others[others > -1]
    print(f"\n{label}: {len(found)} consultas, {len(pairs)} comparações entre pessoas diferentes")
    print("limiar  não reconhece  confunde (par)  desconhecido vira alguém*  cadastrado vira outro")
    for limit in (0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65):
        top2 = np.sort(others, axis=1)[:, -2:]
        stranger = (top2[:, 1] >= limit) & (top2[:, 1] - top2[:, 0] >= speakers.MARGIN)
        best = np.sort(score, axis=1)[:, -2:]
        sure = (best[:, 1] >= limit) & (best[:, 1] - best[:, 0] >= speakers.MARGIN)
        right = score.argmax(axis=1) == own
        print(f"{limit:.2f}    {100 * np.mean(~(sure & right)):6.2f}%      {100 * np.mean(pairs >= limit):7.3f}%"
              f"          {100 * np.mean(stranger):6.2f}%                  {100 * np.mean(sure & ~right):6.2f}%")
print(f"\n* com {len(names) - 1} pessoas cadastradas, bem mais que uma casa.")
