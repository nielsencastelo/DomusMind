"""Inglês e espanhol nas ordens e respostas sobre aparelhos. Sem rede e sem modelo.

As regras de policy.py são em português. Aqui uma ordem em outro idioma vira a forma equivalente em português.
"""

import re

STATES = {
    "on": ("ligado", "on", "encendido"),
    "off": ("desligado", "off", "apagado"),
    "unavailable": ("indisponível", "unavailable", "no disponible"),
    "unknown": ("com estado desconhecido", "in an unknown state", "en estado desconocido"),
}
SAY = {
    "forbidden": (
        "Portas, portões, fechaduras e alarmes estão fora do meu alcance.",
        "Doors, gates, locks and alarms are out of my reach.",
        "Puertas, portones, cerraduras y alarmas están fuera de mi alcance.",
    ),
    "none": (
        "Ainda não estou ligado a nenhum aparelho da casa. Cadastre um em Automação.",
        "I am not connected to any device yet. Add one in Automation.",
        "Todavía no estoy conectado a ningún aparato. Agrega uno en Automatización.",
    ),
    "disabled": (
        "Ligar e desligar está desativado. Ative a permissão em Assistente.",
        "Turning devices on and off is disabled. Allow it in Assistant.",
        "Encender y apagar está desactivado. Activa el permiso en Asistente.",
    ),
    "which": ("Qual aparelho? Posso controlar: {names}.", "Which device? I can control: {names}.", "¿Qué aparato? Puedo controlar: {names}."),
    "missing": (
        "Não encontrei esse aparelho. Posso controlar: {names}.",
        "I could not find that device. I can control: {names}.",
        "No encontré ese aparato. Puedo controlar: {names}.",
    ),
    "repeat": ("Qual deles: {names}? Repita com o nome.", "Which one: {names}? Say it again with the name.", "¿Cuál: {names}? Repite con el nombre."),
    "state": ("{name}: {state}.", "{name}: {state}.", "{name}: {state}."),
    "done": ("{name}: {state}. Estado confirmado.", "{name}: {state}. Confirmed.", "{name}: {state}. Confirmado."),
    "failed": (
        "Enviei o comando, mas {name} aparece {state}.",
        "I sent the command, but {name} is {state}.",
        "Envié la orden, pero {name} aparece {state}.",
    ),
}
AND = (" e ", " and ", " y ")


def column(language):
    return {"en-US": 1, "es-ES": 2}.get(language, 0)


def say(language, key, state="", names="", **values):
    i = column(language)
    return SAY[key][i].format(
        state=STATES[state][i] if state in STATES else state, names=names.replace(" ou ", AND[i]), **values
    )


# "Not", "don't", "how", "when" e "no" ficam de fora: não são ordens.
EN = r"^(?:(?:please|hey|hi|hello|ok|okay|domus|can|could|would|will|you|i|d|want|need|like|to|now|just|let|s|and|then|so) )*"
EN_VERB = r"(?:turn|switch|power|shut)"
EN_ORDER = (
    re.compile(EN + EN_VERB + r" (?P<way>on|off)(?P<what>(?: .*)?)$"),
    re.compile(EN + EN_VERB + r"(?P<what> .+?) (?P<way>on|off)(?: (?:please|now|again|for me|domus|too|thanks|thank you))*$"),
)
EN_STATE = re.compile(EN + r"(?:is|are) (?P<what>.+?) (?:still |now |turned |switched )*(?P<way>on|off)(?: (?:now|please|domus))*$")
ES = (
    r"^(?:(?:por favor|hola|oye|domus|quiero|quisiera|queria|me|gustaria|necesito|puedes|podrias|podes|puede|que|yo|tu|ahora"
    r"|entonces|y|vamos|a) )*"
)
ES_ORDER = re.compile(
    ES + r"(?:(?P<on>enciend[aeo]s?|encender|encende|prend[aeo]s?|prender|activ[ae]|activar|conect[ae]|conectar)"
    r"|(?P<off>apag(?:a|ar|ue|ues)|desactiv[ae]|desactivar|desconect[ae]|desconectar))(?:me)?(?P<it>l[ao]s?)?\b(?P<what>.*)$"
)
GATES = re.compile(r"(?:open|close|lock|unlock|arm|disarm|cierr[ae]|cerrar|bloque[ae]|desbloque[ae]|desbloquear)\b")
EXTRA = re.compile(r"\b(?:please|now|again|for me|domus|too|thanks|thank you|por favor|porfa|ahora|ya|gracias|otra vez|de nuevo|tambien)\b")
ARTICLE = re.compile(r"^(?:the|my|that|this|la|el|las|los|mi) ")
PRONOUN = ("it", "them", "that", "this", "la", "lo", "las", "los", "eso", "esa", "ese")
LIGHTS = ("luz", "luzes", "luces", "lampada", "lampara", "light", "lights", "lamp")
JOINS = (" in ", " in the ", " of the ", " de ", " de la ", " del ", " en ", " en la ", " en el ")


def target(text):
    text = " ".join(EXTRA.sub(" ", text).split())
    return "ela" if text in PRONOUN else ARTICLE.sub("", text)


def portuguese(q):
    """Recebe a fala normalizada e devolve a forma em português; sem ordem reconhecida, devolve igual."""
    for order in EN_ORDER:
        if m := order.match(q):
            return f"{'ligue' if m['way'] == 'on' else 'desligue'} {target(m['what'])}".strip()
    if m := EN_STATE.match(q):
        return f"{target(m['what'])} esta ligada"
    if m := ES_ORDER.match(q):
        return f"{'ligue' if m['on'] else 'desligue'} {target(m['what']) or ('ela' if m['it'] else '')}".strip()
    for polite in (EN, ES):
        if GATES.match(q[re.match(polite, q).end():]):
            return "abra"
    return re.sub(r"\b(?:encendid|prendid)([ao]s?)\b", r"ligad\1", q)
