"""Pessoas na imagem, mesmo de costas ou sem rosto visível, com YOLOX-S no processador. Só conta e localiza: não diz quem é."""

import hashlib
import threading
from pathlib import Path

import cv2
import numpy as np

import faces

FILES = {"object_detection_yolox_2022nov.onnx": (
    "object_detection_yolox/", "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063")}
SIZE, SURE, OVERLAP = 640, 0.45, 0.5


def _grid():
    cells, steps = [], []
    for step in (8, 16, 32):
        n = SIZE // step
        x, y = np.meshgrid(np.arange(n), np.arange(n))
        cells.append(np.stack((x, y), 2).reshape(-1, 2))
        steps.append(np.full((n * n, 1), step))
    return np.concatenate(cells), np.concatenate(steps)


class Engine:
    def __init__(self, folder):
        self.path, self.lock, self.net = Path(folder) / next(iter(FILES)), threading.Lock(), None
        self.cells, self.steps = _grid()

    def available(self):
        return self.path.is_file()

    def load(self):
        if not self.net:
            if not self.available():
                raise faces.Problem("models_missing", "Falta o detector de pessoas. Reconstrua o Studio ou rode python people.py.", 503)
            raw = self.path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != FILES[self.path.name][1]:
                raise faces.Problem("models_missing", "O detector de pessoas está corrompido. Rode python people.py.", 503)
            import onnxruntime

            onnxruntime.disable_telemetry_events()
            options = onnxruntime.SessionOptions()
            options.intra_op_num_threads = 4
            self.net = onnxruntime.InferenceSession(raw, options, providers=["CPUExecutionProvider"])
        return self.net

    def find(self, frame):
        """Caixas [x, y, largura, altura] de 0 a 1, da maior para a menor."""
        h, w = frame.shape[:2]
        scale = SIZE / max(h, w)
        small = cv2.resize(frame, (max(1, round(w * scale)), max(1, round(h * scale))))
        board = np.full((SIZE, SIZE, 3), 114, np.float32)
        board[: small.shape[0], : small.shape[1]] = small[:, :, ::-1]
        with self.lock:
            net = self.load()
            out = net.run(None, {net.get_inputs()[0].name: board.transpose(2, 0, 1)[None]})[0][0]
        score = out[:, 4] * out[:, 5]  # classe 0: pessoa
        keep = score > SURE
        if not keep.any():
            return []
        out, score, cells, steps = out[keep], score[keep], self.cells[keep], self.steps[keep]
        middle, size = (out[:, :2] + cells) * steps / scale, np.exp(out[:, 2:4]) * steps / scale
        boxes = np.concatenate([middle - size / 2, size], axis=1)
        chosen = cv2.dnn.NMSBoxes(boxes.tolist(), score.tolist(), SURE, OVERLAP)
        found = []
        for i in np.array(chosen).flatten():
            x, y, bw, bh = boxes[i]
            left, top, right, bottom = max(0, x), max(0, y), min(w, x + bw), min(h, y + bh)
            found.append([round(float(v), 4) for v in (left / w, top / h, (right - left) / w, (bottom - top) / h)])
        return sorted(found, key=lambda b: -b[2] * b[3])[:12]


if __name__ == "__main__":
    faces.download(faces.FOLDER, faces.ZOO, FILES)
