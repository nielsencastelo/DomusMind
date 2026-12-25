"""Mede o reconhecimento facial com o motor do Studio na base pública LFW.

Uso: python tests/bench/bench_faces.py <pasta lfw_funneled> <pairs.txt> [pares por classe]
Pares iguais medem quem deixa de ser reconhecido; pares diferentes, quem é confundido. Usa studio/.modelos.
"""

import multiprocessing as mp
import os
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
import cv2
import numpy as np

import faces

engine = None


def start():
    global engine
    cv2.setNumThreads(1)
    engine = faces.Engine(faces.FOLDER)


def vector(path):
    begin = time.perf_counter()
    found = engine.faces(cv2.imread(path))
    ms = (time.perf_counter() - begin) * 1000
    return path, found[0]["vector"] if found else None, ms


def main():
    root, limit = Path(sys.argv[1]), int(sys.argv[3]) if len(sys.argv) > 3 else 1500
    file = lambda name, n: str(root / name / f"{name}_{int(n):04d}.jpg")
    same, other = [], []
    for line in Path(sys.argv[2]).read_text().splitlines():
        p = line.split("\t")
        if len(p) == 3:
            same.append((file(p[0], p[1]), file(p[0], p[2])))
        elif len(p) == 4:
            other.append((file(p[0], p[1]), file(p[2], p[3])))
    random.seed(1)
    same, other = (random.sample(x, min(limit, len(x))) for x in (same, other))
    paths = sorted({p for pair in same + other for p in pair})
    with mp.Pool(max(1, min(8, (os.cpu_count() or 2) // 2)), start) as pool:
        done = pool.map(vector, paths, chunksize=32)
    vectors = {p: v for p, v, _ in done}
    times = sorted(ms for *_, ms in done)
    print(f"fotos {len(paths)}, sem rosto {sum(v is None for v in vectors.values())}, "
          f"ms por foto: mediana {times[len(times) // 2]:.0f}, p95 {times[int(len(times) * .95)]:.0f} (1 thread)")
    score = lambda pairs: np.array([vectors[a] @ vectors[b] for a, b in pairs if vectors[a] is not None and vectors[b] is not None])
    s, o = score(same), score(other)
    print(f"pares iguais {len(s)}, diferentes {len(o)}")
    for t in (0.30, 0.363, 0.40, 0.42, 0.45, 0.50):
        print(f"limiar {t:.3f}: não reconhece {np.mean(s < t):.2%}, confunde {np.mean(o >= t):.3%}{'  <- atual' if t == faces.THRESHOLD else ''}")


if __name__ == "__main__":
    main()
