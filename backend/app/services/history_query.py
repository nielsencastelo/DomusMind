"""Entende a pergunta e escreve a resposta por regras, em português, inglês e espanhol. Sem modelo de linguagem e sem rede."""

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

# rótulo do Frigate: português, inglês, espanhol e outras palavras que o citam na pergunta
LABELS = {
    "person": ("pessoa", "person", "persona", "pessoas alguem gente quem people someone anyone somebody anybody who personas alguien quien"),
    "cat": ("gato", "cat", "gato", "gatos gata cats"),
    "dog": ("cachorro", "dog", "perro", "cachorros cao caes dogs perros"),
    "car": ("carro", "car", "coche", "carros cars coches auto autos"),
    "motorcycle": ("moto", "motorcycle", "moto", "motos motocicleta motorcycles"),
    "bicycle": ("bicicleta", "bicycle", "bicicleta", "bicicletas bike bikes bicycles"),
    "bird": ("pássaro", "bird", "pájaro", "passaro passaros birds pajaro pajaros"),
    "package": ("pacote", "package", "paquete", "pacotes encomenda packages paquetes"),
}
LANG = {"pt": 0, "en": 1, "es": 2}
WORDS = {
    w: n for n, ws in {
        1: "um uma one an un", 2: "dois duas two dos", 3: "tres three", 4: "quatro four cuatro", 5: "cinco five", 6: "seis six",
        7: "sete seven siete", 8: "oito eight ocho", 9: "nove nine nueve", 10: "dez ten diez", 12: "doze twelve doce",
        15: "quinze fifteen quince", 20: "vinte twenty veinte", 24: "vinte e quatro", 30: "trinta thirty treinta",
        48: "quarenta e oito",
    }.items() for w in ([ws] if " e " in ws else ws.split())
}
_N = r"(\d{1,3}|" + "|".join(sorted(WORDS, key=len, reverse=True)) + ")"
LAST = re.compile(rf"\b(?:ultim[ao]s?|last|past)(?: {_N})? (minut|hor|hour|di|day)[a-z]*\b")
AGO = re.compile(rf"\b(?:{_N} (minut|hor|hour|di|day)[a-z]* (?:pra ca|para ca|ate agora))\b")
HALF = re.compile(r"\b(?:ultima meia hora|last half hour|ultima media hora)\b")
_T = r"(\d{1,2})(?:h|:| h)?(\d{2})?(?: horas| hours)?"
BETWEEN = re.compile(rf"\b(?:entre|between)(?: as| a| las| la)? {_T} (?:e|and|y)(?: as| a| las| la)? {_T}\b")
SINCE = re.compile(rf"\b(?:desde|since)(?: as| a| las| la)? {_T}\b")
YESTERDAY = re.compile(r"\b(?:ontem|yesterday|ayer|anoche|last night)\b")
TODAY = re.compile(r"\b(?:hoje|today|hoy|tonight|this (?:morning|afternoon|evening)|esta (?:manha|manana|tarde|noite|noche|madrugada))\b")
PARTS = (
    (r"madrugada|before dawn", 0, 6), (r"manha|manana|morning", 6, 12), (r"tarde|afternoon", 12, 18),
    (r"noite|noche|anoche|night|tonight|evening", 18, 24),
)
# Tempo citado que não sei calcular: melhor perguntar do que responder sobre outro período.
OTHER_TIME = re.compile(
    r"\b(?:semanas?|mes|meses|anos?|weeks?|months?|years?|anteontem|anteayer|segunda|terca|quarta|quinta|sexta|sabado|domingo"
    r"|monday|tuesday|wednesday|thursday|friday|saturday|sunday|lunes|martes|miercoles|jueves|viernes|natal|christmas"
    r"|ago|atras|depois das|antes das|after|before|\d{1,2} (?:horas|h)|\d{1,2}h\d{0,2}|\d{1,2}:\d{2}|as \d{1,2}|(?:am|pm))\b"
)
PLACE = re.compile(
    r"\b(?:n[oa]s?|em|d[oa]s?|pel[oa]s?|in the|in|at the|at|on the|from the|en el|en la|en los|en las|en|del|de la|por la|por el) ([a-z]+)"
)
NOT_PLACE = set(
    "ultimo ultima ultimos ultimas last past hoje ontem today yesterday hoy ayer manha manana tarde noite noche madrugada morning"
    " afternoon evening night casa home house camera cameras camara camaras periodo hora horas dia dias minuto minutos hour hours"
    " day days minute minutes the meu minha meus minhas my mi mis minha todas todos all lugar algum alguma".split()
) | {w for names in LABELS.values() for v in names[:3] + tuple(names[3].split()) for w in [v]}
ASKED = {
    "pt": re.compile(r"\b(?:o que (?:foi que )?(?:aconteceu|houve|rolou|teve|passou)|(?:aconteceu|houve|teve|rolou) (?:algo|alguma coisa|algum movimento|movimento|alguma movimentacao)"
                     r"|(?:alguem|algum \w+|quem) (?:passou|apareceu|entrou|esteve)|(?:apareceu|passou|entrou) (?:alguem|algum|alguma)|que horas .*(?:passou|apareceu))\b"),
    "en": re.compile(r"\b(?:what happened|did anything happen|was there any (?:movement|activity)|did (?:anyone|someone|any \w+) (?:come|pass|show|enter)|who (?:came|passed|was))\b"),
    "es": re.compile(r"\b(?:que (?:paso|sucedio|ocurrio)|(?:paso|hubo) (?:algo|algun movimiento|movimiento)|(?:alguien|quien) (?:paso|aparecio|entro|estuvo))\b"),
}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return " ".join(re.sub(r"[^a-z0-9:]+", " ", "".join(c for c in text if not unicodedata.combining(c))).split())


@dataclass
class Asked:
    start: datetime | None = None
    end: datetime | None = None
    area: str | None = None
    labels: set[str] = field(default_factory=set)
    needs: str | None = None
    options: list[str] = field(default_factory=list)
    timed: bool = False  # a pessoa citou um período


def _interval(q: str, now: datetime, tz: ZoneInfo) -> tuple[datetime, datetime, bool] | None:
    if HALF.search(q):
        return now - timedelta(minutes=30), now, True
    if m := LAST.search(q) or AGO.search(q):
        n = int(WORDS.get(m.group(1), m.group(1) or 1))
        unit = {"m": "minutes", "h": "hours", "d": "days"}[m.group(2)[0]]
        return (now - timedelta(**{unit: n}), now, True) if n else None
    local = now.astimezone(tz)
    day = local.date() - timedelta(days=1) if YESTERDAY.search(q) else local.date()
    at = lambda h, m=0: (
        datetime.combine(day + timedelta(days=h // 24), time(h % 24, m), tz).astimezone(timezone.utc)
    )
    try:
        if m := BETWEEN.search(q):
            start, end = at(int(m[1]), int(m[2] or 0)), at(int(m[3]), int(m[4] or 0))
            return (start, min(end, now), True) if start < min(end, now) else None
        if m := SINCE.search(q):
            start = at(int(m[1]), int(m[2] or 0))
            return (start, now, True) if start < now else None
    except ValueError:
        return None
    if OTHER_TIME.search(q):
        return None
    dated = YESTERDAY.search(q) or TODAY.search(q)
    for rule, first, last in PARTS:
        if re.search(rf"\b(?:{rule})\b", q):
            start, end = at(first), min(at(last), now)
            return (start, end, True) if start < end else None
    if dated:
        return at(0), min(at(24), now), True
    return now - timedelta(hours=24), now, False


def understand(question: str, now: datetime, tz: ZoneInfo, areas: dict[str, str]) -> Asked:
    """areas: nome interno -> nome para a pessoa, só as permitidas a quem pergunta."""
    q = norm(question)
    asked = Asked()
    for label, names in LABELS.items():
        if set(q.split()) & {norm(n) for n in names[:3]} | set(q.split()) & set(names[3].split()):
            asked.labels.add(label)
    found = {}  # texto citado -> áreas
    for name, shown in areas.items():
        for text in {norm(name), norm(shown)} - {""}:
            if re.search(rf"\b{re.escape(text)}\b", q):
                found.setdefault(text, set()).add(name)
    longest = [t for t in found if not any(t != o and re.search(rf"\b{re.escape(t)}\b", o) for o in found)]
    hits = set().union(*(found[t] for t in longest))
    if not hits:
        for m in PLACE.finditer(q):
            word = m.group(1)
            if word in NOT_PLACE or word in WORDS:
                continue
            close = {n for n, shown in areas.items() if norm(shown).split()[:1] == [word] or norm(name_or(n)).split()[:1] == [word]}
            hits, asked.needs = close, None if close else "area"
            if close:
                break
    if len(hits) == 1:
        asked.area, asked.needs = next(iter(hits)), None
    elif hits or asked.needs:
        asked.needs, asked.options = "area", sorted(hits or areas)
    span = _interval(q, now, tz)
    if span:
        asked.start, asked.end, asked.timed = span
    elif not asked.needs:
        asked.needs = "interval"
    return asked


def name_or(name: str) -> str:
    return name.replace("_", " ")


def history_language(question: str) -> str | None:
    """Idioma, se a frase pergunta pelo que aconteceu; None para outras conversas."""
    q = norm(question)
    return next((lang for lang, rule in ASKED.items() if rule.search(q)), None)


SAY = {
    "pt": dict(
        area="De qual área? Posso consultar: {0}.", no_area="Nenhuma área disponível para este acesso.",
        interval="De qual período? Diga, por exemplo, “nas últimas duas horas” ou “ontem”.",
        span="entre {0} e {1}", all="Em toda a casa", place="{0}", some="{0}, {1}: {2}.", at="às {0}, {1}",
        many="{0}, {1}: {2} registros ({3}). O mais recente foi às {4}, {5}.", none="{0}, {1}: nenhum evento registrado{2}.",
        of=" de {0}", partial=" O registro desse período está incompleto; pode ter havido mais.",
        unsure="{0}, {1}: não encontrei eventos{2}, mas o registro desse período está incompleto. Não dá para afirmar que nada aconteceu.",
    ),
    "en": dict(
        area="Which area? I can check: {0}.", no_area="No area is available for this access.",
        interval="Which period? Say, for example, “in the last two hours” or “yesterday”.",
        span="between {0} and {1}", all="Whole house", place="{0}", some="{0}, {1}: {2}.", at="at {0}, {1}",
        many="{0}, {1}: {2} records ({3}). The latest was at {4}, {5}.", none="{0}, {1}: no recorded events{2}.",
        of=" of {0}", partial=" The record for this period is incomplete; there may have been more.",
        unsure="{0}, {1}: I found no events{2}, but the record for this period is incomplete. I can't say nothing happened.",
    ),
    "es": dict(
        area="¿De qué área? Puedo consultar: {0}.", no_area="Ningún área disponible para este acceso.",
        interval="¿De qué período? Di, por ejemplo, “en las últimas dos horas” o “ayer”.",
        span="entre las {0} y las {1}", all="En toda la casa", place="{0}", some="{0}, {1}: {2}.", at="a las {0}, {1}",
        many="{0}, {1}: {2} registros ({3}). El más reciente fue a las {4}, {5}.", none="{0}, {1}: ningún evento registrado{2}.",
        of=" de {0}", partial=" El registro de este período está incompleto; pudo haber más.",
        unsure="{0}, {1}: no encontré eventos{2}, pero el registro de este período está incompleto. No puedo afirmar que no pasó nada.",
    ),
}


def shown_label(label: str, lang: str) -> str:
    return LABELS[label][LANG[lang]] if label in LABELS else label


def reply(asked: Asked, events, counts: Counter, coverage: str, areas: dict[str, str], now: datetime, tz: ZoneInfo, lang: str) -> str:
    """events: do mais recente ao mais antigo, com occurred_at e label."""
    say = SAY[lang]
    if asked.needs == "area":
        shown = ", ".join(areas.get(o, o) for o in asked.options)
        return say["area"].format(shown) if shown else say["no_area"]
    if asked.needs:
        return say["interval"]
    today = now.astimezone(tz).date()

    def clock(when):
        t = when.astimezone(tz)
        hour = (f"{t.hour}h{t.minute:02d}" if t.minute else f"{t.hour}h") if lang == "pt" else f"{t.hour:02d}:{t.minute:02d}"
        return hour if t.date() == today else f"{hour} ({t.month}/{t.day})" if lang == "en" else f"{hour} ({t.day:02d}/{t.month:02d})"

    span = say["span"].format(clock(asked.start), clock(asked.end))
    shown = areas.get(asked.area, asked.area) if asked.area else say["all"]
    place = shown[:1].upper() + shown[1:]
    of = say["of"].format(", ".join(shown_label(x, lang) for x in sorted(asked.labels))) if asked.labels else ""
    if not events:
        return say["none" if coverage == "complete" else "unsure"].format(place, span, of)
    total = sum(counts.values())
    if total <= 5:
        listed = "; ".join(say["at"].format(clock(e.occurred_at), shown_label(e.label, lang)) for e in reversed(events))
        text = say["some"].format(place, span, listed)
    else:
        kinds = ", ".join(f"{n} {shown_label(x, lang)}" for x, n in counts.most_common(5))
        text = say["many"].format(place, span, total, kinds, clock(events[0].occurred_at), shown_label(events[0].label, lang))
    return text if coverage == "complete" else text + say["partial"]
