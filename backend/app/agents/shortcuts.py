"""Comandos de luz conhecidos, lidos por regras. Só a frase inteira conta; o resto segue para o modelo."""

import re

from app.services.history_query import norm

_ON = "ligue|liga|ligar|acenda|acende|acender|turn on|switch on|enciende|encender|prende"
_OFF = "desligue|desliga|desligar|apague|apaga|apagar|turn off|switch off"
_LIGHT = "(?:as |a |the |la |las )?(?:luz|luzes|lampada|lampadas|light|lights|luces)"
_OF = "(?:de la|de los|de las|del|en el|en la|in the|of the|in|d[aeo]s?|n[ao]s?)"
_CALL = "(?:domus|domusmind|dominus)"
PT = re.compile(rf"(?:{_CALL} )?(?:por favor )?(?:(?P<on>{_ON})|(?P<off>{_OFF})) {_LIGHT} {_OF} (?P<room>.+?)(?: por favor| please)?")
EN = re.compile(rf"(?:{_CALL} )?(?:please )?(?:(?P<on>turn on|switch on)|(?P<off>turn off|switch off)) the (?P<room>.+?) lights?(?: please)?")


def light(text: str, rooms: dict[str, str]) -> tuple[str, str] | None:
    """(cômodo, on|off) se a frase é exatamente um comando e cita um único cômodo do cadastro. rooms: nome -> nome mostrado."""
    q = norm(text)
    m = PT.fullmatch(q) or EN.fullmatch(q)
    if not m:
        return None
    asked = m["room"]
    hits = {name for name, shown in rooms.items() if asked in (norm(name.replace("_", " ")), norm(shown))}
    return (hits.pop(), "on" if m["on"] else "off") if len(hits) == 1 else None
