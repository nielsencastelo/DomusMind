"""Voz e visão ao mesmo tempo na mesma GPU: latência e pico de memória. Fala e imagem sintéticas; só usa o Ollama deste computador.

Uso (Windows, com faster-whisper instalado): python tests/bench/bench_gpu.py [modelo de visão] [modelo de fala] [segundos por fase]
"""

import base64
import ctypes
import json
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import wave
from pathlib import Path

import cv2
import numpy as np
from faster_whisper import WhisperModel

VISION = sys.argv[1] if len(sys.argv) > 1 else "gemma4:e4b"
SPEECH = sys.argv[2] if len(sys.argv) > 2 else "medium"
SECONDS = int(sys.argv[3]) if len(sys.argv) > 3 else 15


def used() -> tuple[int, float]:
    """VRAM usada em MiB e RAM usada em GiB, do computador inteiro."""
    class Memory(ctypes.Structure):
        _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong), *[(f"f{i}", ctypes.c_ulonglong) for i in range(7)]]
    memory = Memory(size=ctypes.sizeof(Memory))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    gpu = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    return int(gpu.stdout.split()[0]), (memory.f0 - memory.f1) / 2**30


def picture() -> str:
    image = np.full((480, 640, 3), 210, np.uint8)
    cv2.rectangle(image, (60, 260), (300, 420), (40, 60, 180), -1)
    cv2.circle(image, (470, 160), 80, (30, 170, 60), -1)
    return base64.b64encode(cv2.imencode(".jpg", image)[1]).decode()


def see(image: str) -> None:
    body = {"model": VISION, "stream": False, "think": False, "keep_alive": "2m", "options": {"num_predict": 60, "temperature": 0},
            "messages": [{"role": "user", "content": "Descreva a imagem em uma frase curta.", "images": [image]}]}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(), {"content-type": "application/json"})
    if not json.load(urllib.request.urlopen(request, timeout=120))["message"]["content"].strip():
        raise RuntimeError("resposta vazia")


def phase(name: str, jobs: dict) -> None:
    times, errors, peak, stop = {k: [] for k in jobs}, [], [0, 0.0], time.time() + SECONDS

    def loop(key, job):
        while time.time() < stop:
            start = time.perf_counter()
            try:
                job()
                times[key].append((time.perf_counter() - start) * 1000)
            except Exception as e:  # noqa: BLE001 — erro é resultado da medição
                errors.append(f"{key}: {type(e).__name__} {e}"[:120])
                time.sleep(1)

    threads = [threading.Thread(target=loop, args=item) for item in jobs.items()]
    [t.start() for t in threads]
    while any(t.is_alive() for t in threads):
        peak = [max(a, b) for a, b in zip(peak, used())]
        time.sleep(0.3)
    for key, values in times.items():
        p95 = sorted(values)[max(0, round(len(values) * 0.95) - 1)] if values else 0
        print(f"{name:9} {key:5} n={len(values):3} mediana {statistics.median(values or [0]):6.0f} ms  p95 {p95:6.0f} ms")
    print(f"{name:9} pico VRAM {peak[0]} MiB  RAM {peak[1]:.1f} GiB  erros {len(errors)} {errors[:2]}")


idle = used()
print(f"antes     VRAM {idle[0]} MiB  RAM {idle[1]:.1f} GiB  ({VISION}, whisper {SPEECH} int8_float16)")
with tempfile.TemporaryDirectory() as folder:
    wav = Path(folder) / "a.wav"
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                    f"$s.SetOutputToWaveFile('{wav}', (New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,'Sixteen','Mono'))); $s.Speak('O que aconteceu no quintal nas últimas duas horas?'); $s.Dispose()"], check=True)
    with wave.open(str(wav)) as f:
        speech = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    whisper = WhisperModel(SPEECH, device="cuda", compute_type="int8_float16")

    def hear():
        if not "".join(s.text for s in whisper.transcribe(speech, language="pt", vad_filter=True)[0]).strip():
            raise RuntimeError("transcrição vazia")

    image = picture()
    for _ in range(3):  # aquecimento
        hear()
        see(image)
    phase("só voz", {"voz": hear})
    phase("só visão", {"visao": lambda: see(image)})
    phase("juntas", {"voz": hear, "visao": lambda: see(image)})
