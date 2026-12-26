"""Reconhecimento facial local: detecta, cadastra e identifica. Nenhuma foto é guardada e nada sai deste computador.

O resultado serve para tratar a pessoa pelo nome. Uma foto impressa engana o modelo, então ele nunca libera permissão nem ação.
"""

import hashlib
import json
import os
import re
import threading
import time
import unicodedata
import uuid
from pathlib import Path

import cv2
import numpy as np
from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel, ConfigDict, Field

import store

SCHEMA = 1
MODEL = "sface-2021dec"  # assinaturas de modelos diferentes não se comparam
MAX_PEOPLE, MIN_SAMPLES, MAX_SAMPLES = 20, 3, 5
# Medidos em tests/bench/bench_faces.py; veja docs/rostos/decisoes.md antes de mudar.
THRESHOLD, MARGIN = 0.42, 0.05
DETECT, MIN_FACE = 0.8, 80
NAME = r"^[^\W\d_](?:[^\W\d_]|[ '’.-]){0,39}$"
ZOO = "https://media.githubusercontent.com/media/opencv/opencv_zoo/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/"
FILES = {
    "face_detection_yunet_2023mar.onnx": (
        "face_detection_yunet/", "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"),
    "face_recognition_sface_2021dec.onnx": (
        "face_recognition_sface/", "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79"),
}


class Problem(Exception):
    """Recusa com código estável para a interface e texto para a pessoa."""

    def __init__(self, code, message, status=422):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


class Person(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^p-[a-f0-9]{12}$")
    name: str = Field(pattern=NAME)
    model: str = MODEL
    vectors: list[list[float]] = Field(min_length=1, max_length=MAX_SAMPLES)
    consent_at: float
    created_at: float
    updated_at: float


class Data(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = SCHEMA
    enabled: bool = False
    cloud_name: bool = False
    people: list[Person] = Field(default_factory=list, max_length=MAX_PEOPLE)


class Engine:
    """YuNet e SFace no processador, pelo OpenCV que o Studio já usa."""

    def __init__(self, folder):
        self.folder, self.lock, self.nets = Path(folder), threading.Lock(), None

    def available(self):
        return all((self.folder / name).is_file() for name in FILES)

    def load(self):
        if self.nets:
            return self.nets
        if not self.available():
            raise Problem("models_missing", "Faltam os modelos de rosto. Reconstrua o Studio ou rode python faces.py.", 503)
        paths = []
        for name, (_, digest) in FILES.items():
            path = self.folder / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise Problem("models_missing", "Um modelo de rosto está corrompido. Rode python faces.py.", 503)
            paths.append(str(path))
        self.nets = (
            cv2.FaceDetectorYN.create(paths[0], "", (320, 320), DETECT, 0.3, 50),
            cv2.FaceRecognizerSF.create(paths[1], ""),
        )
        return self.nets

    def faces(self, frame):
        """Rostos do maior para o menor: box [x, y, largura, altura], nitidez, brilho e assinatura normalizada."""
        with self.lock:  # as redes do OpenCV guardam estado e não aceitam chamadas simultâneas
            detector, recognizer = self.load()
            h, w = frame.shape[:2]
            detector.setInputSize((w, h))
            _, found = detector.detect(frame)
            result = []
            for row in [] if found is None else found:
                crop = recognizer.alignCrop(frame, row)
                gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
                vector = recognizer.feature(crop).flatten().astype(float)
                x, y = max(0, int(row[0])), max(0, int(row[1]))
                result.append(dict(
                    box=[x, y, min(w - x, int(row[2])), min(h - y, int(row[3]))],
                    sharp=float(cv2.Laplacian(gray, cv2.CV_64F).var()),
                    light=float(gray.mean()),
                    vector=vector / (np.linalg.norm(vector) or 1),
                ))
        return sorted(result, key=lambda f: -f["box"][2] * f["box"][3])


def usable(found):
    """O único rosto da foto, se servir para cadastro."""
    if not found:
        raise Problem("no_face", "Não encontrei um rosto. Olhe para a câmera, com luz de frente.")
    if len(found) > 1:
        raise Problem("many_faces", "Há mais de um rosto. Deixe só a pessoa que será cadastrada.")
    face = found[0]
    if min(face["box"][2:]) < MIN_FACE:
        raise Problem("too_small", "O rosto está longe. Chegue mais perto da câmera.")
    if not 45 <= face["light"] <= 215:
        raise Problem("bad_light", "A luz não está boa. Evite contraluz e ambiente escuro.")
    if face["sharp"] < 25:
        raise Problem("blurry", "A foto saiu tremida. Fique parado um instante.")
    return face


class Book:
    """Cadastro cifrado em faces.bin, separado de settings.bin para que versões anteriores o ignorem.

    As regras valem também para vozes: speakers.py troca só o modelo, os limites e os textos.
    """

    Data, Person, model = Data, Person, MODEL
    threshold, margin, same = THRESHOLD, MARGIN, THRESHOLD  # same: entre amostras do mesmo cadastro
    TEXT = dict(
        broken="O cadastro de rostos não abre com esta STORAGE_KEY. Restaure a chave ou apague todos os rostos.",
        disabled="O reconhecimento facial está desligado.",
        differ="As fotos não parecem da mesma pessoa. Tire todas de novo.",
        taken="Este rosto parece já estar cadastrado com outro nome.",
    )

    def sample(self, frame):
        """Assinatura de uma amostra, se ela servir para cadastro."""
        return usable(self.engine.faces(frame))["vector"]

    def __init__(self, path: Path, vault: Fernet, engine: Engine):
        self.path, self.vault, self.engine = path, vault, engine
        self.data, self.broken = self.Data(), False
        if path.exists():
            try:
                data = json.loads(vault.decrypt(path.read_bytes()))
                self.data = self.Data.model_validate(data)
                self.broken = self.data.version != SCHEMA
            except (InvalidToken, ValueError):
                self.broken = True
            if self.broken:  # o Studio abre sem o recurso e o arquivo fica intacto
                self.data = self.Data()

    @property
    def enabled(self):
        return self.data.enabled and not self.broken

    def commit(self, **changes):
        if self.broken:
            raise Problem("store_broken", self.TEXT["broken"], 409)
        new = self.Data.model_validate({**self.data.model_dump(), **changes})
        store.write(self.path, self.vault.encrypt(new.model_dump_json().encode()))
        self.data = new

    def require(self):
        if self.broken:
            self.commit()
        if not self.data.enabled:
            raise Problem("disabled", self.TEXT["disabled"], 409)

    def person(self, person_id):
        for p in self.data.people:
            if p.id == person_id:
                return p
        raise Problem("not_found", "Pessoa não cadastrada.", 404)

    def rank(self, vector, skip=""):
        """(semelhança, pessoa) da mais parecida para a menos; vale a melhor amostra de cada uma."""
        scores = [
            (max(float(np.dot(vector, v)) for v in p.vectors), p)
            for p in self.data.people
            if p.model == self.model and p.id != skip
        ]
        return sorted(scores, key=lambda s: -s[0])

    def match(self, vector):
        ranked = self.rank(vector)
        if not ranked or ranked[0][0] < self.threshold:
            return None
        if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < self.margin:
            return None  # duas pessoas parecidas: melhor não dizer do que trocar
        return ranked[0][1]

    def identify(self, frame):
        self.require()
        found = [(f, self.match(f["vector"])) for f in self.engine.faces(frame)]
        # A mesma pessoa não aparece duas vezes: o rosto menor vira desconhecido.
        seen, result = set(), []
        for face, person in found:
            if person and person.id in seen:
                person = None
            if person:
                seen.add(person.id)
            result.append(dict(box=face["box"], person=dict(id=person.id, name=person.name) if person else None))
        return result

    def enroll(self, name, frames, person_id="", vectors=None):
        """Cadastra ou refaz as amostras de uma pessoa. vectors: rostos já separados de uma imagem com mais gente."""
        self.require()
        name = " ".join(name.split())
        if not re.match(NAME, name):
            raise Problem("bad_name", "Use só letras no nome, até 40.")
        old = self.person(person_id) if person_id else None
        if any(plain(p.name) == plain(name) for p in self.data.people if p is not old):
            raise Problem("name_taken", "Já existe alguém com esse nome. Use um apelido ou sobrenome.", 409)
        if not old and len(self.data.people) >= MAX_PEOPLE:
            raise Problem("full", "Limite de pessoas atingido.", 409)
        vectors = vectors or [self.sample(f) for f in frames]
        for i, v in enumerate(vectors):
            if any(float(np.dot(v, o)) < self.same for o in vectors[:i]):
                raise Problem("samples_differ", self.TEXT["differ"])
        for v in vectors:
            ranked = self.rank(v, skip=person_id)
            if ranked and ranked[0][0] >= self.threshold:
                raise Problem("already_enrolled", self.TEXT["taken"], 409)
        now = time.time()
        person = self.Person(
            id=person_id or "p-" + uuid.uuid4().hex[:12], name=name, vectors=[v.tolist() for v in vectors],
            consent_at=now, created_at=old.created_at if old else now, updated_at=now,
        )
        self.commit(people=[p for p in self.data.people if p.id != person_id] + [person])
        return person

    def rename(self, person_id, name):
        old = self.person(person_id)
        name = " ".join(name.split())
        if not re.match(NAME, name):
            raise Problem("bad_name", "Use só letras no nome, até 40.")
        if any(plain(p.name) == plain(name) for p in self.data.people if p is not old):
            raise Problem("name_taken", "Já existe alguém com esse nome. Use um apelido ou sobrenome.", 409)
        new = old.model_copy(update=dict(name=name, updated_at=time.time()))
        self.commit(people=[new if p is old else p for p in self.data.people])

    def forget(self, person_id):
        """Apaga nome e assinaturas. Funciona com o recurso desligado."""
        gone = self.person(person_id)
        self.commit(people=[p for p in self.data.people if p is not gone])

    def wipe(self):
        """Apaga tudo e desliga, mesmo que o arquivo não abra."""
        self.path.unlink(missing_ok=True)
        self.data, self.broken = self.Data(), False


def plain(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", "".join(c for c in text if not unicodedata.combining(c))).split())


# Frases inteiras, sobre o texto sem acento: “quem está na lista?” e “não cadastre meu rosto” não entram.
START = (
    r"^(?:(?:oi|ola|ei|domus|dominus|por favor|voce|vc|pode|poderia|consegue|quero|queria|gostaria de|eu|que|entao|agora|e"
    r"|hey|please|can you|could you|i want to|i want you to|puedes|quiero|hola) )*"
)
END = r"(?: (?:agora|por favor|domus|dominus|now|please|ahora))*$"
ME = re.compile(START + (
    r"(?:quem (?:que )?(?:e que )?(?:eu )?sou(?: eu)?|(?:sabe|sabes|diga|me diga|adivinha) quem (?:eu )?sou(?: eu)?"
    r"|(?:ta |esta )?me (?:reconhece|reconhecendo|conhece)|who am i|(?:do you )?know who i am"
    r"|(?:do you )?recogni[sz]e me|quien soy(?: yo)?|sabes quien soy|me reconoces)") + END)
WHERE = (
    r"(?: (?:ai|aqui|ali|na camera|na imagem|na foto|na webcam|na minha frente|there|here|in the picture|in the photo"
    r"|on camera|on the camera|ahi|en la camara|en la foto|en la imagen))?"
)
WHO = re.compile(START + (
    r"(?:quem (?:e que )?(?:esta|ta|aparece)" + WHERE + r"|quem (?:voce |vc )?(?:ve|esta vendo|ta vendo|reconhece)" + WHERE
    + r"|quem e (?:essa|esta|esse|este)(?: (?:pessoa|homem|mulher|cara|menina|menino))?" + WHERE + r"|quem sao (?:essas|estas) pessoas" + WHERE
    + r"|who (?:is|s)" + WHERE + r"|who (?:do|can) you (?:see|recogni[sz]e)" + WHERE + r"|who is this(?: person)?"
    + r"|quien (?:esta|aparece)" + WHERE + r"|a quien (?:ves|reconoces)" + WHERE + r"|quien es (?:esta|esa) persona)") + END)
FACE = r"(?:(?:o|a|my|mi|meu|minha|nosso) )*(?:rosto|face|cara|cadastro facial|rostro)"
ENROLL = re.compile(START + (
    r"(?:cadastr\w+|registr\w+|memoriz\w+|aprend\w+|grav\w+|guard\w+|salv\w+|decor\w+|lembr\w+ d\w|fazer|faca"
    r"|register|enroll|enrol|learn|save|remember) ") + FACE + r"\b")
FORGET = re.compile(START + (
    r"(?:esquec\w+|apag\w+|remov\w+|exclu\w+|delet\w+|forget|delete|remove|olvid\w+|borr\w+|elimin\w+) ") + FACE + r"\b")


def intent(question):
    q = plain(question)
    for kind, rule in (("enroll", ENROLL), ("forget", FORGET), ("me", ME), ("who", WHO)):
        if rule.search(q):
            return kind
    return None


SAY = {
    "pt-BR": dict(
        enroll="Vamos cadastrar seu rosto. Abri a tela de rostos: diga seu nome, autorize e olhe para a câmera.",
        forget="Abri a tela de rostos. Escolha a pessoa e confirme para apagar o cadastro.",
        camera="Preciso ver você. Ligue a webcam e pergunte de novo.",
        me="Você parece ser {0}.", stranger="Vejo você, mas ainda não conheço seu rosto. Se quiser, diga “cadastre meu rosto”.",
        nobody="Não vejo nenhum rosto com clareza.", several="Vejo mais de uma pessoa. Fique só você na imagem para eu dizer.",
        who="Parece ser {0}.", plus="Também vejo {0} que não conheço.", unknown="Vejo {0} que não conheço.",
        one="uma pessoa", many="{0} pessoas", and_=" e ",
    ),
    "en-US": dict(
        enroll="Let's register your face. I opened the faces screen: enter your name, give consent and look at the camera.",
        forget="I opened the faces screen. Choose the person and confirm to delete the record.",
        camera="I need to see you. Turn on the webcam and ask again.",
        me="You look like {0}.", stranger="I can see you, but I don't know your face yet. If you like, say “register my face”.",
        nobody="I can't see any face clearly.", several="I see more than one person. Be alone in the picture so I can tell.",
        who="It looks like {0}.", plus="I also see {0} I don't know.", unknown="I see {0} I don't know.",
        one="one person", many="{0} people", and_=" and ",
    ),
    "es-ES": dict(
        enroll="Vamos a registrar tu rostro. Abrí la pantalla de rostros: escribe tu nombre, autoriza y mira a la cámara.",
        forget="Abrí la pantalla de rostros. Elige a la persona y confirma para borrar el registro.",
        camera="Necesito verte. Enciende la cámara web y pregunta de nuevo.",
        me="Pareces ser {0}.", stranger="Te veo, pero aún no conozco tu rostro. Si quieres, di “registra mi rostro”.",
        nobody="No veo ningún rostro con claridad.", several="Veo más de una persona. Quédate solo en la imagen para que pueda decirlo.",
        who="Parece ser {0}.", plus="También veo {0} que no conozco.", unknown="Veo {0} que no conozco.",
        one="una persona", many="{0} personas", and_=" y ",
    ),
}


def answer(kind, language, found=None):
    """Frase fixa: o modelo de linguagem não participa de quem é quem."""
    say = SAY[language]
    if kind in ("enroll", "forget") or found is None:
        return say[kind if kind in ("enroll", "forget") else "camera"]
    if not found:
        return say["nobody"]
    names = [f["person"]["name"] for f in found if f["person"]]
    if kind == "me":
        if len(found) > 1:
            return say["several"]
        return say["me"].format(names[0]) if names else say["stranger"]
    others = len(found) - len(names)
    count = say["one"] if others == 1 else say["many"].format(others)
    if not names:
        return say["unknown"].format(count)
    joined = ", ".join(names[:-1]) + say["and_"] + names[-1] if len(names) > 1 else names[0]
    return say["who"].format(joined) + (" " + say["plus"].format(count) if others else "")


def download(folder, base=ZOO, files=FILES, whole=False):
    """Baixa os modelos uma vez, na instalação, e confere o SHA-256. Com whole, o lugar já inclui o nome do arquivo."""
    import httpx

    folder.mkdir(parents=True, exist_ok=True)
    for name, (place, digest) in files.items():
        path = folder / name
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
            print("ok", name)
            continue
        r = httpx.get(base + place + ("" if whole else name), follow_redirects=True, timeout=600)
        r.raise_for_status()
        if hashlib.sha256(r.content).hexdigest() != digest:
            raise SystemExit(f"{name}: SHA-256 inesperado; nada foi gravado.")
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(r.content)
        tmp.replace(path)
        print("baixado", name)


FOLDER = Path(os.getenv("DM_FACES", Path(__file__).resolve().parent / ".modelos"))

if __name__ == "__main__":
    download(FOLDER)
