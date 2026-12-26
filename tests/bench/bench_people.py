"""Detector de pessoas com fotos da base LFW, lidas direto do lfw.tgz. Uso: python tests/bench/bench_people.py lfw.tgz"""

import sys
import tarfile
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
import faces
import people

engine, rng, total, seen, both, times = people.Engine(faces.FOLDER), np.random.default_rng(3), 0, 0, 0, []
photos = []
with tarfile.open(sys.argv[1]) as tar:
    for m in tar:
        if m.name.endswith(".jpg") and rng.random() < 0.05:
            photos.append(cv2.imdecode(np.frombuffer(tar.extractfile(m).read(), np.uint8), cv2.IMREAD_COLOR))
        if len(photos) >= 120:
            break
for size in (250, 120):  # perto e longe da câmera
    seen, both, times = 0, 0, []
    for a, b in zip(photos[::2], photos[1::2]):
        for pair in ((a,), (a, b)):
            scene = np.full((480, 640, 3), 120, np.uint8)
            for i, p in enumerate(pair):
                x = 40 + 320 * i
                scene[480 - size:, x:x + size] = cv2.resize(p, (size, size))
            start = time.perf_counter()
            n = len(engine.find(scene))
            times.append((time.perf_counter() - start) * 1000)
            seen, both = seen + (len(pair) == 1 and n >= 1), both + (len(pair) == 2 and n >= 2)
    print(f"foto de {size} px: uma pessoa vista em {seen} de {len(photos) // 2}; duas em {both} de {len(photos) // 2}; mediana {np.median(times):.0f} ms")
print("sem ninguém:", sum(bool(engine.find(rng.integers(0, 255, (480, 640, 3), np.uint8))) for _ in range(20)), "alarmes em 20 imagens de ruído")
