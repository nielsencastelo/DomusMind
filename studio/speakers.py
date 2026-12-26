"""Reconhecimento local de quem fala: cadastra e identifica pela voz. Nenhuma gravação é guardada e nada sai deste computador.

Experimental. Serve para tratar a pessoa pelo nome: gravação ou imitação engana o modelo, então ele nunca libera o que estava proibido. A trava de voz (trust) só acrescenta uma recusa: quem não parece cadastrado conversa, mas não manda.
"""

import hashlib
import importlib.util
import io
import re
import threading
import wave
from pathlib import Path

import numpy as np
from pydantic import ConfigDict, Field

import faces
from faces import END, START, Problem, plain

MODEL = "campplus-zh-en-2024"  # assinaturas de modelos diferentes não se comparam
# Medidos em tests/bench/bench_speakers.py; veja docs/vozes/decisoes.md antes de mudar.
THRESHOLD, MARGIN, SAME = 0.6, 0.05, 0.45
# Para obedecer ou não, a pergunta é outra: é a voz de um cadastrado ou de um estranho? Medido em tests/bench/bench_short.py.
OBEY, MAYBE, TINY = 0.45, 0.35, 0.6  # semelhança que basta; que basta logo depois de uma certa; e segundos de fala que não dizem nada
RATE, MIN_SPEECH, MIN_ENROLL, MAX_SPEECH = 16000, 1.5, 3.0, 12.0  # segundos de fala, sem as pausas
RELEASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/"
FILES = {
    "3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx": (
        "", "53cab20ba8f2eb2f6e2d89ecc18e88ef3222169b61b4419cbc13666744a4574b"),
}
CLIP = 0.005  # parte das amostras no limite do microfone que ainda se aceita
FRAME, HOP, FFT, MELS = 400, 160, 512, 80


def _mel(hz):
    return 1127 * np.log(1 + np.asarray(hz) / 700)


def _bank():
    """Filtros triangulares na escala mel, de 20 Hz a 8 kHz, como no Kaldi."""
    edges = np.linspace(_mel(20), _mel(RATE / 2), MELS + 2)
    bins = _mel(np.arange(FFT // 2) * RATE / FFT)
    left, center, right = edges[:-2, None], edges[1:-1, None], edges[2:, None]
    return np.maximum(0, np.minimum((bins - left) / (center - left), (right - bins) / (right - center)))


BANK = _bank()
WINDOW = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(FRAME) / (FRAME - 1))) ** 0.85


def features(sound):
    """Energia em 80 faixas por quadro de 25 ms, sem a média: tira parte do efeito do microfone."""
    frames = np.lib.stride_tricks.sliding_window_view(sound.astype(np.float64), FRAME)[::HOP]
    frames = frames - frames.mean(axis=1, keepdims=True)
    frames = np.concatenate([frames[:, :1] * 0.03, frames[:, 1:] - 0.97 * frames[:, :-1]], axis=1) * WINDOW
    power = np.abs(np.fft.rfft(frames, FFT)[:, : FFT // 2]) ** 2
    mel = np.log(np.maximum(power @ BANK.T, np.finfo(np.float32).eps))
    return (mel - mel.mean(axis=0)).astype(np.float32)


def read(raw):
    """WAV de 16 kHz, mono e 16 bits, como o painel grava. De -1 a 1."""
    try:
        with wave.open(io.BytesIO(raw)) as f:
            if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (RATE, 1, 2):
                raise ValueError
            return np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    except (wave.Error, EOFError, ValueError):
        raise Problem("bad_audio", "Áudio inválido.") from None


def speech(sound):
    """Só os trechos com fala, sem as pausas, até MAX_SPEECH."""
    n = len(sound) // HOP
    if n < 10:
        return sound[:0]
    level = np.sqrt((sound[: n * HOP].reshape(n, HOP) ** 2).mean(axis=1))
    level = np.convolve(level, np.ones(9) / 9, "same")
    loud = level > max(0.004, np.percentile(level, 95) * 0.12)
    keep = np.convolve(loud, np.ones(15), "same") > 0
    return sound[: n * HOP].reshape(n, HOP)[keep].ravel()[: int(MAX_SPEECH * RATE)]


def usable(sound):
    """Fala boa o bastante para cadastro."""
    if np.mean(np.abs(sound) > 0.985) > CLIP:
        raise Problem("too_loud", "O som estourou. Afaste um pouco o microfone.")
    talk = speech(sound)
    if len(talk) < MIN_ENROLL * RATE:
        raise Problem("too_short", "Ouvi pouca fala. Leia a frase inteira, sem pressa.")
    if np.sqrt(np.mean(talk**2)) < 0.01:
        raise Problem("too_quiet", "A voz está baixa. Fale mais perto do microfone.")
    return talk


class Voice(faces.Person):
    model: str = MODEL


class Data(faces.Data):
    model_config = ConfigDict(extra="forbid")
    people: list[Voice] = Field(default_factory=list, max_length=faces.MAX_PEOPLE)


class Engine:
    """CAM++ no processador, pelo ONNX Runtime."""

    def __init__(self, folder):
        self.folder, self.lock, self.net = Path(folder), threading.Lock(), None

    def available(self):
        return bool(importlib.util.find_spec("onnxruntime")) and all((self.folder / name).is_file() for name in FILES)

    def load(self):
        if not self.net:
            if not self.available():
                raise Problem("models_missing", "Falta o modelo de voz. Reconstrua o Studio ou rode python speakers.py.", 503)
            (name, (_, digest)), = FILES.items()
            raw = (self.folder / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise Problem("models_missing", "O modelo de voz está corrompido. Rode python speakers.py.", 503)
            import onnxruntime

            onnxruntime.disable_telemetry_events()
            options = onnxruntime.SessionOptions()
            options.intra_op_num_threads = 2
            self.net = onnxruntime.InferenceSession(raw, options, providers=["CPUExecutionProvider"])
        return self.net

    def vector(self, talk):
        with self.lock:
            net = self.load()
            v = net.run(None, {net.get_inputs()[0].name: features(talk)[None]})[0].ravel().astype(float)
        return v / (np.linalg.norm(v) or 1)


class Book(faces.Book):
    """Cadastro cifrado em speakers.bin, com as mesmas regras do cadastro de rostos."""

    Data, Person, model = Data, Voice, MODEL
    threshold, margin, same = THRESHOLD, MARGIN, SAME
    TEXT = dict(
        broken="O cadastro de vozes não abre com esta STORAGE_KEY. Restaure a chave ou apague todas as vozes.",
        disabled="O reconhecimento de voz está desligado.",
        differ="As gravações não parecem da mesma pessoa. Grave todas de novo.",
        taken="Esta voz parece já estar cadastrada com outro nome.",
    )

    def sample(self, sound):
        return self.engine.vector(usable(sound))

    def identify(self, sound):
        """("ok", pessoa), ("unknown", None) ou ("short", None), se houve pouca fala para decidir."""
        self.require()
        talk = speech(sound)
        if len(talk) < MIN_SPEECH * RATE:
            return "short", None
        person = self.match(self.engine.vector(talk))
        return ("ok", dict(id=person.id, name=person.name)) if person else ("unknown", None)

    def trust(self, sound):
        """Obedecer a esta voz? yes, maybe (só se acabou de ouvir alguém cadastrado), tiny (fala curta demais) ou no."""
        self.require()
        talk = speech(sound)
        if len(talk) < TINY * RATE:
            return "tiny"
        best = max((score for score, _ in self.rank(self.engine.vector(talk))), default=0)
        return "yes" if best >= OBEY else "maybe" if best >= MAYBE else "no"


VOICE = r"(?:(?:a|my|mi|minha|nossa|la) )*(?:voz|voice)"
WHO = re.compile(START + (
    r"(?:quem (?:e que )?(?:esta|ta) falando(?: (?:com voce|comigo|agora|ai|aqui))?|de quem e (?:essa|esta|a minha) voz"
    r"|(?:voce )?(?:reconhece|conhece) (?:a )?minha voz|who (?:is|s) (?:speaking|talking)(?: to you)?|whose voice is this"
    r"|(?:do you )?(?:recogni[sz]e|know) my voice|quien (?:esta hablando|habla)|de quien es esta voz|reconoces mi voz)") + END)
ENROLL = re.compile(START + (
    r"(?:cadastr\w+|registr\w+|memoriz\w+|aprend\w+|grav\w+|guard\w+|salv\w+|decor\w+"
    r"|register|enroll|enrol|learn|save|remember) ") + VOICE + END)
FORGET = re.compile(START + (
    r"(?:esquec\w+|apag\w+|remov\w+|exclu\w+|delet\w+|forget|delete|remove|olvid\w+|borr\w+|elimin\w+) ") + VOICE + END)


def intent(question):
    q = plain(question)
    return next((kind for kind, rule in (("enroll", ENROLL), ("forget", FORGET), ("who", WHO)) if rule.search(q)), None)


SAY = {
    "pt-BR": dict(
        enroll="Vamos cadastrar sua voz. Abri a tela de vozes: diga seu nome, autorize e leia as frases.",
        forget="Abri a tela de vozes. Escolha a pessoa e confirme para apagar o cadastro.",
        who="Pela voz, parece ser {0}.", stranger="Não reconheço esta voz. Se quiser, diga “cadastre minha voz”.",
        short="Ouvi pouca fala para reconhecer. Diga uma frase maior.",
        silent="Pergunte falando, na conversa por voz, para eu ouvir você.",
    ),
    "en-US": dict(
        enroll="Let's register your voice. I opened the voices screen: enter your name, give consent and read the sentences.",
        forget="I opened the voices screen. Choose the person and confirm to delete the record.",
        who="By the voice, it sounds like {0}.", stranger="I don't recognize this voice. If you like, say “register my voice”.",
        short="I heard too little speech to recognize you. Say a longer sentence.",
        silent="Ask out loud, in the voice conversation, so I can hear you.",
    ),
    "es-ES": dict(
        enroll="Vamos a registrar tu voz. Abrí la pantalla de voces: escribe tu nombre, autoriza y lee las frases.",
        forget="Abrí la pantalla de voces. Elige a la persona y confirma para borrar el registro.",
        who="Por la voz, pareces ser {0}.", stranger="No reconozco esta voz. Si quieres, di “registra mi voz”.",
        short="Oí muy poca voz para reconocerte. Di una frase más larga.",
        silent="Pregunta hablando, en la conversación por voz, para que pueda oírte.",
    ),
}


def answer(kind, language, person=None, heard=""):
    """Frase fixa: o modelo de linguagem não participa de quem é quem."""
    say = SAY[language]
    if kind != "who":
        return say[kind]
    return say["who"].format(person["name"]) if person else say[{"short": "short", "unknown": "stranger"}.get(heard, "silent")]


if __name__ == "__main__":
    faces.download(faces.FOLDER, RELEASE, FILES)
