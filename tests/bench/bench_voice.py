"""Vocabulário da casa na transcrição: antes e depois, com fala sintética do Windows. Nada sai da máquina.

Uso (Windows, com faster-whisper instalado): python tests/bench/bench_voice.py [modelo] [compute_type]
"""

import json
import statistics
import subprocess
import sys
import tempfile
import time
import unicodedata
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.services.vocabulary import hotwords, reliable

NAMES = ["edícula", "lavabo", "mezanino", "closet da Nina", "ateliê do Tonho", "copa", "abajur Bruxelas", "plafon do Zeca",
         "varanda gourmet", "quartinho do Bento", "despensa", "luminária Tatuí"]
PHRASES = ["Apague a luz {0} {1}.", "O que aconteceu {2} {1} hoje?"]
CONTROL = ["Qual é a capital da França?", "Conte uma piada curta.", "Que horas são agora?", "Vai chover amanhã de manhã?",
           "Me explique o que é inflação.", "Quanto é doze vezes nove?"]
FEM = {"edícula", "copa", "varanda gourmet", "despensa", "luminária Tatuí"}
MODEL = sys.argv[1] if len(sys.argv) > 1 else "small"
TYPE = sys.argv[2] if len(sys.argv) > 2 else "int8_float16"


def norm(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return " ".join("".join(c if c.isalnum() else " " for c in text if not unicodedata.combining(c)).split())


def speak(folder, items):
    script = ["Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer",
              "$s.SelectVoice('Microsoft Maria Desktop')",
              "$f = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,'Sixteen','Mono')"]
    for i, (text, rate) in enumerate(items):
        script.append(f"$s.Rate = {rate}; $s.SetOutputToWaveFile('{folder}\\{i}.wav', $f); $s.Speak('{text}')")
    file = Path(folder, "fala.ps1")
    file.write_text("\n".join([*script, "$s.Dispose()"]), encoding="utf-8-sig")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(file)], check=True)
    for i in range(len(items)):
        with wave.open(str(Path(folder, f"{i}.wav"))) as w:
            yield np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def noisy(audio, rng, snr=8):
    noise = rng.normal(0, 1, len(audio)).astype(np.float32)
    return audio + noise * np.sqrt(np.mean(audio**2) / 10 ** (snr / 10))


def main():
    from faster_whisper import WhisperModel

    model = WhisperModel(MODEL, device="cuda", compute_type=TYPE)
    rng = np.random.default_rng(7)
    items = [(p.format("da" if n in FEM else "do", n, "na" if n in FEM else "no"), rate) for n in NAMES for p, rate in zip(PHRASES, (0, 3))]
    targets = [n for n in NAMES for _ in PHRASES]
    with tempfile.TemporaryDirectory() as folder:
        spoken = list(speak(folder, items + [(c, 0) for c in CONTROL]))
    clean, control = spoken[:len(items)], spoken[len(items):]
    audios = [(a, t) for a, t in zip(clean, targets)] + [(noisy(a, rng), t) for a, t in zip(clean, targets)]
    second = 16000
    quiet = {
        "silêncio": np.zeros(5 * second, np.float32), "ruído branco": rng.normal(0, .02, 5 * second).astype(np.float32),
        "ruído forte": rng.normal(0, .15, 5 * second).astype(np.float32),
        "zumbido 60 Hz": (.1 * np.sin(2 * np.pi * 60 * np.arange(5 * second) / second)).astype(np.float32),
        "estalos": (rng.random(5 * second) > .9995).astype(np.float32) * .8,
    }

    def run(audio, words):
        start = time.perf_counter()
        parts, _ = model.transcribe(audio, language="pt", beam_size=5, best_of=5, vad_filter=True, hotwords=words)
        text = " ".join(s.text for s in parts if reliable(s)).strip()
        return text, (time.perf_counter() - start) * 1000

    for _ in range(3):
        run(clean[0], None)
    for name, words in (("sem vocabulário", None), ("com vocabulário", hotwords(NAMES))):
        found = [(run(a, words), t) for a, t in audios]
        ok = [norm(t) in norm(text) for (text, _), t in found]
        half, ms = len(clean), sorted(ms for (_, ms), _ in found)
        print(f"{MODEL} {TYPE} · {name}: limpo {sum(ok[:half])}/{half}, com ruído {sum(ok[half:])}/{half}, "
              f"mediana {statistics.median(ms):.0f} ms, p95 {ms[int(len(ms) * .95)]:.0f} ms (n={len(ms)})")
        same = [norm(run(a, words)[0]) == norm(c) for a, c in zip(control, CONTROL)]
        print(f"   frases sem nomes da casa, transcritas iguais: {sum(same)}/{len(same)}")
        print("   erros:", json.dumps([[t, text] for ((text, _), t), good in zip(found, ok) if not good][:6], ensure_ascii=False))
        print("   sem fala:", json.dumps({k: run(a, words)[0] for k, a in quiet.items()}, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    main()
