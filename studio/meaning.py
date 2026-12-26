"""Sentido de uma frase em 384 números (embedding), no processador e sem internet: “cafezinho” fica perto de “café sem açúcar”."""

import hashlib
import threading
from pathlib import Path

import numpy as np

import faces

MODEL, SIZE = "minilm-l12-multi-q8", 384  # vetores de modelos diferentes não se comparam
HUB = "https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2/resolve/2c4055b12046f11709e9df2c122e59ffbdc2f900/"
NET, WORDS = "meaning_minilm.onnx", "meaning_minilm.json"
FILES = {
    NET: ("onnx/model_quantized.onnx", "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc"),
    WORDS: ("tokenizer.json", "b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441"),
}


class Engine:
    def __init__(self, folder):
        self.folder, self.lock, self.net, self.failed = Path(folder), threading.Lock(), None, False

    def available(self):
        return not self.failed and all((self.folder / n).is_file() for n in FILES)

    def load(self):
        if self.net:
            return
        raw = {n: (self.folder / n).read_bytes() for n in FILES}
        if any(hashlib.sha256(raw[n]).hexdigest() != digest for n, (_, digest) in FILES.items()):
            raise ValueError("modelo corrompido")
        import onnxruntime
        from tokenizers import Tokenizer

        onnxruntime.disable_telemetry_events()
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 2
        self.words = Tokenizer.from_str(raw[WORDS].decode())
        self.words.no_padding()
        self.words.enable_truncation(128)
        self.net = onnxruntime.InferenceSession(raw[NET], options, providers=["CPUExecutionProvider"])

    def embed(self, texts):
        """Um vetor de norma 1 por texto. None se o modelo faltar: a busca continua só por palavras."""
        if not texts or not self.available():
            return [None] * len(texts)
        with self.lock:
            try:
                self.load()
                return [self._one(t) for t in texts]
            except Exception:
                self.failed = True
                return [None] * len(texts)

    def _one(self, text):
        ids = np.array([self.words.encode(text).ids], np.int64)
        out = self.net.run(None, {"input_ids": ids, "attention_mask": np.ones_like(ids), "token_type_ids": np.zeros_like(ids)})[0][0].mean(0)
        return (out / (np.linalg.norm(out) or 1)).astype(np.float32)


if __name__ == "__main__":
    # O endereço traz o caminho do repositório; o arquivo local fica com nome próprio.
    faces.download(faces.FOLDER, HUB, FILES, whole=True)
