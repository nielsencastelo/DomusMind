"""Ouvir e falar neste computador, no processador: Whisper para a fala e Kokoro para a voz. Nada sai da máquina.

Instalação, uma vez e com internet: pip install -r requirements-local.txt && python local_voice.py
"""

import hashlib
import importlib.util
import os
import re
import shutil
import tarfile
import threading
from pathlib import Path

import numpy as np

import faces

HF = "https://huggingface.co/Systran/faster-whisper-small/resolve/536b0662742c02347bc0e980a01041f333bce120/"
WHISPER = {
    "config.json": ("", "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828"),
    "model.bin": ("", "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671"),
    "tokenizer.json": ("", "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab"),
    "vocabulary.txt": ("", "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913"),
}
KOKORO = "kokoro-multi-lang-v1_0"
RELEASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/"
PACKAGE = {KOKORO + ".tar.bz2": ("", "554078e536e7f426be00f3bda601307dbc26b3baa3607af962abe61fe167c25c")}
# Vozes femininas de cada idioma: pf_dora, af_heart e ef_dora.
VOICES = {"pt-BR": ("pt-br", 42), "en-US": ("en-us", 3), "es-ES": ("es", 28)}
CODES = {"pt": "pt-BR", "en": "en-US", "es": "es-ES"}
RATE = 24000  # a mesma da voz do Gemini: o painel toca do mesmo jeito
THREADS = max(2, min(8, (os.cpu_count() or 4) * 2 // 3))


def clean(text):
    """Tira o que não se fala: marcação, endereços e símbolos."""
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[*`~]+", "", text)
    text = re.sub(r"[_#>|]+", " ", text)
    text = "".join(c for c in text if ord(c) < 0x2190 or c.isalpha())
    return " ".join(text.split())


def sentences(text, limit=220):
    """Frases curtas: a primeira começa a tocar enquanto as outras são geradas."""
    result = []
    for part in re.split(r"(?<=[.!?…])\s+", clean(text)):
        while len(part) > limit:
            cut = max(part.rfind(", ", 0, limit), part.rfind(" ", 0, limit))
            cut = cut if cut > 0 else limit
            result.append(part[:cut + 1].strip())
            part = part[cut + 1:]
        if re.search(r"\w", part):
            result.append(part.strip())
    return result


class Local:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.hearing, self.speaking, self.ear, self.mouths = threading.Lock(), threading.Lock(), None, {}

    def installed(self, module, *files):
        return bool(importlib.util.find_spec(module)) and all((self.folder / f).is_file() for f in files)

    def hears(self):
        return self.installed("faster_whisper", *("whisper-small/" + f for f in WHISPER))

    def speaks(self):
        return self.installed("sherpa_onnx", *(f"{KOKORO}/{f}" for f in ("model.onnx", "voices.bin", "tokens.txt")))

    def hear(self, sound, names=()):
        """(texto, idioma) de um som de 16 kHz. Texto vazio se não houver fala clara."""
        with self.hearing:
            if not self.ear:
                from faster_whisper import WhisperModel

                self.ear = WhisperModel(str(self.folder / "whisper-small"), device="cpu", compute_type="int8", cpu_threads=THREADS, local_files_only=True)
            found, info = self.ear.transcribe(
                sound, beam_size=5, vad_filter=True, condition_on_previous_text=False, hotwords=", ".join(["Domus", *names])[:400])
            # Em silêncio ou ruído, o Whisper inventa frases; estes limites as descartam.
            text = " ".join(s.text.strip() for s in found if s.avg_logprob > -1.1 and not (s.no_speech_prob > 0.6 and s.avg_logprob < -0.7))
        return text.strip()[:1400], CODES.get(info.language, "")

    def mouth(self, language):
        code, voice = VOICES.get(language, VOICES["pt-BR"])
        if code not in self.mouths:
            import sherpa_onnx as so

            at = lambda name: str(self.folder / KOKORO / name)
            kokoro = so.OfflineTtsKokoroModelConfig(
                model=at("model.onnx"), voices=at("voices.bin"), tokens=at("tokens.txt"), data_dir=at("espeak-ng-data"), dict_dir=at("dict"),
                lexicon=at("lexicon-us-en.txt") + "," + at("lexicon-zh.txt"), lang=code)
            self.mouths[code] = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(kokoro=kokoro, num_threads=THREADS), max_num_sentences=1))
        return self.mouths[code], voice

    def say(self, sentence, language):
        """PCM de 16 bits, mono, 24 kHz."""
        with self.speaking:
            engine, voice = self.mouth(language)
            sound = np.asarray(engine.generate(sentence, sid=voice, speed=1.0).samples, np.float32)
        return (np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes()

    def warm(self, language):
        """Carrega tudo antes da primeira fala, para ela não demorar."""
        if self.hears():
            self.hear(np.zeros(16000, np.float32))
        if self.speaks():
            self.say("Oi.", language)


def install(folder):
    faces.download(folder / "whisper-small", HF, WHISPER)
    if (folder / KOKORO / "model.onnx").is_file():
        return print("ok", KOKORO)
    faces.download(folder, RELEASE, PACKAGE)
    package, tmp = folder / (KOKORO + ".tar.bz2"), folder / "kokoro.tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    with tarfile.open(package) as tar:
        tar.extractall(tmp, filter="data")
    shutil.rmtree(folder / KOKORO, ignore_errors=True)
    (tmp / KOKORO).replace(folder / KOKORO)  # só aparece pronto se a extração terminou
    shutil.rmtree(tmp, ignore_errors=True)
    package.unlink()


if __name__ == "__main__":
    install(faces.FOLDER)
