"""Rotinas criadas pela conversa ou pela tela: por horário ou por alguém sair ou aparecer na câmera.

O modelo só transforma a fala em um rascunho. O servidor confere cada campo, pergunta o que falta e guarda cifrado.
Não é equipamento de segurança nem de saúde: a câmera pode falhar, e a pessoa pode não ser vista.
"""

import json
import re
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel, ConfigDict, Field, model_validator

import store
from faces import Problem, plain

HOUR = r"^(?:[01]\d|2[0-3]):[0-5]\d$"
WEBCAM = "webcam"  # a principal; outras câmeras USB usam "usb-" e o começo do identificador
CAMERA = r"^[A-Za-z0-9_-]{1,60}$"
LIMIT, ALERTS = 30, 50


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Trigger(Base):
    type: Literal["time", "camera"]
    at: str = Field(default="", pattern=HOUR + "|^$")
    days: list[int] = Field(default_factory=list, max_length=7, description="0 é segunda; vazio é todo dia")
    date: str = Field(default="", pattern=r"^(?:\d{4}-\d{2}-\d{2})?$", description="Só nesta data")
    cameras: list[Annotated[str, Field(pattern=CAMERA)]] = Field(default_factory=list, max_length=8, description="Vazio é todas")
    event: Literal["leaves", "appears"] = "leaves"
    who: str = Field(default="", pattern=r"^(?:p-[a-f0-9]{12})?$", description="Rosto cadastrado; vazio é qualquer pessoa")
    label: str = Field(default="", max_length=60, description="Como a pessoa é chamada: “seu pai”")
    wait: int = Field(default=20, ge=5, le=600, description="Segundos sem ver antes de avisar que saiu")


class Action(Base):
    type: Literal["alert", "say", "device"]
    text: str = Field(default="", max_length=200)
    entity_id: str = Field(default="", max_length=120)
    on: bool = True


class Routine(Base):
    id: str = Field(default="", pattern=r"^(?:r-[a-f0-9]{12})?$")
    name: str = Field(min_length=1, max_length=60)
    enabled: bool = True
    trigger: Trigger
    start: str = Field(default="", pattern=HOUR + "|^$", description="Só vale a partir desta hora")
    end: str = Field(default="", pattern=HOUR + "|^$")
    actions: list[Action] = Field(min_length=1, max_length=6)
    zone: str = Field(default="America/Sao_Paulo", max_length=60)
    last_at: float = 0

    @model_validator(mode="after")
    def complete(self):
        if self.trigger.type == "time" and not self.trigger.at:
            raise ValueError("falta a hora")
        if any(d not in range(7) for d in self.trigger.days) or bool(self.start) != bool(self.end):
            raise ValueError("dias ou intervalo inválidos")
        zone(self.zone)
        return self


class Alert(Base):
    id: str
    at: float
    kind: Literal["alert", "say", "lost"]
    text: str = Field(max_length=300)
    routine: str = ""
    seen: bool = False


class Data(Base):
    version: int = 1
    phone: str = Field(default="", pattern=r"^[a-z0-9_]{0,80}$", description="Serviço notify do Home Assistant")
    cameras: dict[Annotated[str, Field(pattern=r"^(?:webcam|usb-[a-f0-9]{8})$")], Annotated[str, Field(max_length=60)]] = Field(default_factory=dict, max_length=8)
    routines: list[Routine] = Field(default_factory=list, max_length=LIMIT)
    alerts: list[Alert] = Field(default_factory=list, max_length=ALERTS)


def zone(name):
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        raise ValueError("fuso desconhecido") from None


class Book:
    def __init__(self, path: Path, vault: Fernet):
        self.path, self.vault, self.data, self.broken = path, vault, Data(), False
        if path.exists():
            try:
                self.data = Data.model_validate_json(vault.decrypt(path.read_bytes()))
            except (InvalidToken, ValueError):
                self.broken = True

    def commit(self, **changes):
        if self.broken:
            raise Problem("store_broken", "As rotinas não abrem com esta STORAGE_KEY. Restaure a chave.", 409)
        new = Data.model_validate({**self.data.model_dump(), **changes})
        store.write(self.path, self.vault.encrypt(new.model_dump_json().encode()))
        self.data = new

    def get(self, routine_id):
        for r in self.data.routines:
            if r.id == routine_id:
                return r
        raise Problem("not_found", "Rotina não encontrada.", 404)

    def save(self, routine):
        rest = [r for r in self.data.routines if r.id != routine.id]
        if not routine.id:
            if len(rest) >= LIMIT:
                raise Problem("full", "Limite de rotinas atingido.", 409)
            routine = routine.model_copy(update=dict(id="r-" + uuid.uuid4().hex[:12]))
        self.commit(routines=sorted([*(r.model_dump() for r in rest), routine.model_dump()], key=lambda r: r["name"].lower()))
        return routine

    def drop(self, routine_id):
        self.get(routine_id)
        self.commit(routines=[r.model_dump() for r in self.data.routines if r.id != routine_id])

    def alert(self, kind, text, routine=""):
        found = Alert(id=uuid.uuid4().hex[:12], at=time.time(), kind=kind, text=text[:300], routine=routine)
        self.commit(alerts=[*(a.model_dump() for a in self.data.alerts), found.model_dump()][-ALERTS:])
        return found

    def seen(self, alert_id=""):
        self.commit(alerts=[dict(a.model_dump(), seen=a.seen or not alert_id or a.id == alert_id) for a in self.data.alerts])

    def watching(self, camera=""):
        return [r for r in self.data.routines if r.enabled and r.trigger.type == "camera" and (not camera or not r.trigger.cameras or camera in r.trigger.cameras)]


# ── Quando ────────────────────────────────────────────────────────────────────

def in_window(r, now):
    if not r.start:
        return True
    clock = datetime.fromtimestamp(now, zone(r.zone)).strftime("%H:%M")
    return r.start <= clock < r.end if r.start <= r.end else clock >= r.start or clock < r.end


def due(r, now):
    """Chegou a hora? Tolera até 2 minutos de atraso e nunca repete no mesmo dia."""
    t = r.trigger
    if not r.enabled or t.type != "time":
        return False
    local = datetime.fromtimestamp(now, zone(r.zone))
    h, m = map(int, t.at.split(":"))
    moment = local.replace(hour=h, minute=m, second=0, microsecond=0)
    if not timedelta(0) <= local - moment < timedelta(minutes=2) or r.last_at >= moment.timestamp():
        return False
    return local.strftime("%Y-%m-%d") == t.date if t.date else not t.days or local.weekday() in t.days


class Spot:
    """O que uma câmera sabe da pessoa acompanhada."""

    def __init__(self):
        self.box, self.last, self.at, self.streak, self.stranger, self.count = None, 0.0, 0.0, 0, 0, 0

    def sees(self, now, people, seen, who, follow):
        """A pessoa está nesta imagem? seen: rostos como (id ou "", x, y)."""
        inside = lambda b, f: b[0] <= f[1] <= b[0] + b[2] and b[1] <= f[2] <= b[1] + b[3]
        if not who:
            return bool(people)
        for f in seen:
            if f[0] == who:
                self.box = next((b for b in people if inside(b, f)), [f[1] - .1, f[2] - .1, .2, .4])
                self.stranger = 0
                return True
        if not follow or not self.box or not people:
            return False
        # De costas ou de lado o rosto some: segue o corpo mais próximo de onde ela estava.
        x, y = self.box[0] + self.box[2] / 2, self.box[1] + self.box[3] / 2
        far = lambda b: ((b[0] + b[2] / 2 - x) ** 2 + (b[1] + b[3] / 2 - y) ** 2) ** .5
        near = min(people, key=far)
        if far(near) > (.3 if now - self.last < 6 else .15):
            return False
        if any(inside(near, f) and f[0] != who for f in seen):
            self.stranger += 1  # o rosto deste corpo é de outra pessoa
            if self.stranger >= 3:
                return False
        self.box = near
        return True


class Presence:
    """Acompanha uma rotina em todas as câmeras juntas. Trocar de cômodo não é sair: só sai quem nenhuma câmera vê."""

    def __init__(self):
        self.here, self.where, self.last, self.spots = False, "", 0.0, {}

    def update(self, now, camera, people, seen, trigger):
        spot = self.spots.setdefault(camera, Spot())
        found = spot.sees(now, people, seen, trigger.who, self.here and now - spot.last < trigger.wait)
        if (not found and trigger.who and self.here and camera != self.where and people and not spot.count
                and 0 < now - self.last < 20 and not any(f[0] for f in seen)):
            # Sumiu de uma câmera e, logo depois, alguém sem rosto visível entrou em outra que estava vazia: deve ser a mesma pessoa.
            spot.box, spot.stranger, found = people[0], 0, True
        spot.at, spot.count = now, len(people)
        if found:
            self.last, self.where, spot.last, spot.streak = now, camera, now, spot.streak + 1
            if not self.here and spot.streak >= 2:
                self.here = True
                return "appears"
            return None
        spot.streak = 0
        last_seen = self.spots.get(self.where)
        # Se a câmera que a via parou, não dá para concluir que ela saiu.
        if self.here and now - self.last >= trigger.wait and last_seen and now - last_seen.at < 15:
            self.here = False
            self.spots.clear()
            return "leaves"
        return None


# ── Fala ──────────────────────────────────────────────────────────────────────

HINT = re.compile(
    r"\b(?:rotinas?|toda vez|sempre que|todo dia|todos os dias|toda (?:noite|manha|tarde|semana|segunda|terca|quarta|quinta|sexta)|todo (?:sabado|domingo)"
    r"|de olho|vigi\w*|monitor\w*|me (?:avis|cham|alert|lembr|acord)\w*|lembrete|alarme|alerta|as \d{1,2}|as (?:sete|oito|nove|dez|onze)|a uma da|as (?:duas|tres|quatro|cinco|seis) (?:da|e meia|em ponto|horas)|meio dia|meia noite|de segunda a|(?:na|no) (?:segunda|terca|quarta|quinta|sexta|sabado|domingo)|\d{1,2} ?(?:h|horas)|daqui a|amanha|mais tarde|quando|se (?:o|a|meu|minha|alguem|um|uma|ele|ela|eu)"
    r"|programa\w*|agend\w*|every|whenever|when|if|keep an eye|watch|let me know|call me|alert me|remind|at \d|routine|tomorrow"
    r"|cada vez|siempre que|todos los dias|avisame|llamame|vigila|cuando|si (?:mi|alguien|el|ella)|a las \d|recuerdame|manana)\b")
NO = re.compile(r"^(?:(?:nao|cancela\w*|deixa(?: pra la)?|esquece|para|melhor nao|no|cancel|never mind|forget it|dejalo|obrigad[ao]|precisa|quero|thanks|gracias) ?)+$")
ANYONE = re.compile(r"\b(?:alguem|qualquer (?:um|uma|pessoa)|todo mundo|todos|pessoa|gente|anyone|anybody|someone|somebody|alguien|cualquiera|nadie|ninguem)\b")
ME = re.compile(r"^(?:eu|mim|me|voce|i|yo|you|usuario|user)$")
SCHEMA = {  # sem opção vazia em enum: o Gemini recusa o pedido inteiro
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": ["create", "edit", "delete", "pause", "resume", "list", "none"]},
        "target": {"type": "integer", "description": "número da rotina salva, ou 0"},
        "name": {"type": "string"},
        "trigger": {"type": "string", "enum": ["time", "camera", "none"]},
        "at": {"type": "string"},
        "days": {"type": "array", "items": {"type": "integer"}},
        "date": {"type": "string"},
        "cameras": {"type": "array", "items": {"type": "string"}},
        "event": {"type": "string", "enum": ["leaves", "appears", "none"]},
        "who": {"type": "string"},
        "wait": {"type": "integer"},
        "start": {"type": "string"},
        "end": {"type": "string"},
        "actions": {"type": "array", "items": {"type": "object", "properties": {
            "type": {"type": "string", "enum": ["alert", "say", "device"]}, "text": {"type": "string"},
            "device": {"type": "integer"}, "on": {"type": "boolean"}}, "required": ["type"]}},
    },
    # Tudo obrigatório: campo opcional o modelo às vezes esquece, e "entre dez e seis" sumia em silêncio.
    "required": ["intent", "target", "name", "trigger", "at", "days", "date", "cameras", "event", "who", "wait", "start", "end", "actions"],
}
ASK = (
    "Você transforma o que uma pessoa disse em uma rotina da casa. Responda só com o JSON. Agora são {now}.\n"
    "intent: create (algo que deve acontecer depois, em um horário, todo dia, ou quando alguém sair ou aparecer na câmera; inclui lembretes e “apaga a luz às 22h”), "
    "edit (mudar uma rotina salva ou o rascunho), delete (“apaga essa rotina”), pause, resume, list (perguntou quais existem) ou none (pedido para agora, pergunta, conversa, ou fato para guardar, como “lembra que o lixo passa na terça”; lembrete é “me lembra de…”).\n"
    "target: número da rotina salva a que se refere, ou 0.\n"
    "name: nome curto para a rotina.\n"
    "trigger: time ou camera. at: hora HH:MM em 24 h. days: 0 segunda a 6 domingo; vazio é todo dia. date: AAAA-MM-DD se for uma vez só, como “hoje às 22h”, "
    "“amanhã” ou “daqui a 10 minutos”; vazio se repete. Pedido com hora e sem dizer que repete é uma vez só, na próxima ocorrência.\n"
    "event: leaves (sair, sumir, levantar e ir embora) ou appears (chegar, entrar, aparecer). who: a pessoa com as palavras ditas, como “meu pai”, “Ana”, “eu”; "
    "“alguém” se for qualquer pessoa. wait: segundos sem ver antes de avisar, se ela disser. start e end: HH:MM, se só valer em um período: “à noite” é 18:00 a 06:00, “entre dez da noite e seis da manhã” é 22:00 a 06:00. Nunca deixe de fora o período que ela disse.\n"
    "cameras: nomes das câmeras ou cômodos, só se ela disser quais; vazio é todas.\n"
    "actions: alert (avisar, alertar ou chamar quem falou), say (falar uma frase em voz alta: preencha text) ou device (ligar ou desligar: device é o número do aparelho, on true para ligar). "
    "Lembrete é say com o texto do lembrete. Não invente ações que ela não pediu.\n"
    "Em edit, preencha só o que muda e deixe o resto vazio.\n"
    "Aparelhos:\n{devices}\nRotinas salvas:\n{routines}\n{draft}")


def instructions(now, devices, routines, draft, language="pt-BR"):
    return ASK.format(
        now=now, devices="\n".join(f"{i}. {e.name}" for i, e in enumerate(devices, 1)) or "nenhum",
        routines="\n".join(f"{i}. {r.name}: {describe(r, 'pt-BR')}" for i, r in enumerate(routines, 1)) or "nenhuma",
        draft=f"Rascunho em andamento, que a fala pode completar ou mudar (use edit e target 0): {draft}" if draft else "")


def parse(text):
    try:
        found = json.loads(re.search(r"\{.*\}", text, re.S)[0])
        return found if isinstance(found, dict) and found.get("intent") in SCHEMA["properties"]["intent"]["enum"] else None
    except (TypeError, ValueError):
        return None


def merge(base, found, devices):
    """Rascunho com o que veio da fala. Campo vazio não apaga o que já havia; valor fora do formato é ignorado."""
    draft = json.loads(json.dumps(base)) if base else dict(name="", trigger={}, actions=[])
    t = draft["trigger"]
    text = lambda k: str(found.get(k) or "").strip()
    if text("name"):
        draft["name"] = text("name")[:60]
    if found.get("trigger") in ("time", "camera"):
        if t.get("type") not in (None, found["trigger"]):
            t.clear()
        t["type"] = found["trigger"]
    if re.match(HOUR, text("at")):
        t["at"] = text("at")
    days = [d for d in found.get("days") or [] if isinstance(d, int) and 0 <= d <= 6]
    if days:
        t["days"], t["date"] = sorted(set(days)), ""
    if re.match(r"^\d{4}-\d{2}-\d{2}$", text("date")):
        t["date"], t["days"] = text("date"), []
    if text("event") in ("leaves", "appears"):
        t["event"] = text("event")
    if isinstance(found.get("wait"), int) and found["wait"] > 0:
        t["wait"] = min(600, max(5, found["wait"]))
    if re.match(HOUR, text("start")) and re.match(HOUR, text("end")):
        draft["start"], draft["end"] = text("start"), text("end")
    actions = []
    for a in found.get("actions") or []:
        if not isinstance(a, dict):
            continue
        if a.get("type") == "device":
            n = a.get("device")
            if isinstance(n, int) and 1 <= n <= len(devices):
                actions.append(dict(type="device", entity_id=devices[n - 1].entity_id, on=a.get("on") is not False))
        elif a.get("type") == "say" and str(a.get("text") or "").strip():
            actions.append(dict(type="say", text=str(a["text"]).strip()[:200]))
        elif a.get("type") == "alert":
            actions.append(dict(type="alert"))
    if actions:
        draft["actions"] = actions[:6]
    return draft


DAYS = {
    "pt-BR": ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"),
    "en-US": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
    "es-ES": ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"),
}
SAY = {
    "pt-BR": dict(
        leaves="quando {who} sair da vista das câmeras{where}", appears="quando {who} aparecer nas câmeras{where}", anyone="alguém", every="todo dia às {at}", once="em {date} às {at}",
        on_days="{days} às {at}", window=", das {start} às {end}", alert="chamo você", say="digo “{text}”", on="ligo {name}", off="desligo {name}", and_=" e ", you="você",
        saved="Pronto, salvei a rotina “{name}”: {text}.", confirm="Entendi: {text}. Posso ligar a câmera e começar?", started="Pronto, estou de olho. {text}.",
        hour="A que horas?", who="Quem é {label} nos rostos cadastrados? Tenho {names}. Se preferir, diga “qualquer pessoa”.",
        nobody="Ainda não reconheço pelo rosto: {label}. Cadastre a pessoa na Central, com a autorização dela. Quer que, por enquanto, eu vigie qualquer pessoa?",
        what="O que eu faço nessa hora: chamo você, digo algo ou mexo em um aparelho?", when="Quando? Em um horário, ou quando alguém sair ou aparecer na câmera?",
        dropped="Tudo bem, não salvei.", which="Qual rotina? Tenho: {names}.", none="Você ainda não tem rotinas.", list="Suas rotinas: {names}.", delete="Apago a rotina “{name}”?",
        deleted="Apaguei a rotina “{name}”.", paused="Pausei a rotina “{name}”.", resumed="Liguei a rotina “{name}”.", danger="Não coloco {name} em rotina: pode mover ou aquecer algo sem ninguém por perto.",
        left="Atenção! {who} saiu da vista das câmeras.", last="A última vez foi em: {camera}.", came="{who} apareceu em: {camera}.", someone="Alguém", lost="Parei de ver a câmera “{camera}”. A vigilância está parada.",
        dark="A câmera “{camera}” está escura ou coberta. Não consigo vigiar.", time="Está na hora: {name}."),
    "en-US": dict(
        leaves="when {who} leaves the cameras' view{where}", appears="when {who} shows up on the cameras{where}", anyone="someone", every="every day at {at}", once="on {date} at {at}",
        on_days="{days} at {at}", window=", from {start} to {end}", alert="I call you", say="I say “{text}”", on="I turn on {name}", off="I turn off {name}", and_=" and ", you="you",
        saved="Done, I saved the routine “{name}”: {text}.", confirm="Got it: {text}. Can I turn on the camera and start?", started="Done, I'm watching. {text}.",
        hour="At what time?", who="Who is {label} among the registered faces? I have {names}. Or say “anyone”.",
        nobody="I can't recognize by face yet: {label}. Register the person in Home, with their consent. Should I watch for anyone for now?",
        what="What should I do then: call you, say something or switch a device?", when="When? At a time, or when someone leaves or shows up on camera?",
        dropped="All right, I didn't save it.", which="Which routine? I have: {names}.", none="You have no routines yet.", list="Your routines: {names}.", delete="Delete the routine “{name}”?",
        deleted="I deleted the routine “{name}”.", paused="I paused the routine “{name}”.", resumed="I turned on the routine “{name}”.", danger="I won't put {name} in a routine: it may move or heat something with nobody around.",
        left="Attention! {who} left the cameras' view.", last="Last seen at: {camera}.", came="{who} showed up at: {camera}.", someone="Someone", lost="I lost the camera “{camera}”. Watching has stopped.",
        dark="The camera “{camera}” is dark or covered. I can't watch.", time="It's time: {name}."),
    "es-ES": dict(
        leaves="cuando {who} salga de la vista de las cámaras{where}", appears="cuando {who} aparezca en las cámaras{where}", anyone="alguien", every="todos los días a las {at}", once="el {date} a las {at}",
        on_days="{days} a las {at}", window=", de {start} a {end}", alert="te llamo", say="digo “{text}”", on="enciendo {name}", off="apago {name}", and_=" y ", you="tú",
        saved="Listo, guardé la rutina “{name}”: {text}.", confirm="Entendido: {text}. ¿Puedo encender la cámara y empezar?", started="Listo, estoy vigilando. {text}.",
        hour="¿A qué hora?", who="¿Quién es {label} en los rostros registrados? Tengo {names}. O di “cualquiera”.",
        nobody="Todavía no reconozco por el rostro: {label}. Registra a la persona en Inicio, con su autorización. ¿Quieres que por ahora vigile a cualquiera?",
        what="¿Qué hago entonces: te llamo, digo algo o muevo un aparato?", when="¿Cuándo? ¿A una hora, o cuando alguien salga o aparezca en la cámara?",
        dropped="Está bien, no la guardé.", which="¿Qué rutina? Tengo: {names}.", none="Todavía no tienes rutinas.", list="Tus rutinas: {names}.", delete="¿Borro la rutina “{name}”?",
        deleted="Borré la rutina “{name}”.", paused="Pausé la rutina “{name}”.", resumed="Activé la rutina “{name}”.", danger="No pongo {name} en una rutina: puede mover o calentar algo sin nadie cerca.",
        left="¡Atención! {who} salió de la vista de las cámaras.", last="La última vez fue en: {camera}.", came="{who} apareció en: {camera}.", someone="Alguien", lost="Dejé de ver la cámara “{camera}”. La vigilancia está detenida.",
        dark="La cámara “{camera}” está oscura o tapada. No puedo vigilar.", time="Es la hora: {name}."),
}


def yours(label, language):
    """“meu pai”, dito pela pessoa, vira “seu pai” quando o Domus fala com ela."""
    swap = {"pt-BR": (("meu", "seu"), ("minha", "sua"), ("meus", "seus"), ("minhas", "suas")), "en-US": (("my", "your"),), "es-ES": (("mi", "tu"), ("mis", "tus"))}[language]
    pairs = dict(swap)
    return " ".join(pairs.get(w.lower(), w) for w in label.split())


def person(t, language):
    return t.label or SAY[language]["anyone"]


def describe(r, language, devices=(), cameras=None):
    say, t = SAY[language], r.trigger
    if t.type == "camera":
        names = [(cameras or {}).get(c, c) for c in t.cameras]
        when = say[t.event].format(who=person(t, language), where=f" ({', '.join(names)})" if names else "")
    elif t.date:
        when = say["once"].format(date="/".join(reversed(t.date.split("-")[1:])) if language != "en-US" else t.date[5:].replace("-", "/"), at=t.at)
    elif t.days:
        when = say["on_days"].format(days=", ".join(DAYS[language][d] for d in t.days), at=t.at)
    else:
        when = say["every"].format(at=t.at)
    names = {e.entity_id: e.name for e in devices}
    does = [say["alert"] if a.type == "alert" else say["say"].format(text=a.text) if a.type == "say"
            else say["on" if a.on else "off"].format(name=names.get(a.entity_id, a.entity_id)) for a in r.actions]
    done = ", ".join(does[:-1]) + (say["and_"] if len(does) > 1 else "") + does[-1]
    text = when + (say["window"].format(start=r.start, end=r.end) if r.start else "") + ", " + done
    return text[0].upper() + text[1:]


def match_person(label, people):
    """Rosto cadastrado cujo nome foi dito."""
    said = set(plain(label).split())
    found = [p for p in people if set(plain(p.name).split()) & said]
    return found[0] if len(found) == 1 else None
