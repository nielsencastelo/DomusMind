"""Para qual câmera olhar: a que a pessoa citou, a última de que se falava ou todas, quando ela não diz onde."""

import difflib
import json
import re

import policy

# Só com uma destas palavras vale gastar uma leitura para saber para onde olhar.
LOOK = re.compile(
    r"\b(?:olh\w*|procur\w*|ach(?:a|e|ar|ou)|encontr\w*|onde|cade|kd|camera\w*|cameras|ve|ver|veja|vendo|viu|mostr\w*|vigi\w*|acontec\w*|movimento|quem (?:esta|ta|e)|tem (?:algu\w*|gente|um|uma|alguma)|ha (?:algu\w*|gente)"
    r"|(?:esta|ta) (?:tudo )?(?:bem|certo|tranquilo|ok)|tudo (?:bem|certo|tranquilo|ok) (?:na|no|em|la)|fora|quintal|confer\w*|verific\w*|chec\w*|localiz\w*"
    r"|look\w*|find|where|see|seeing|show|check|search|anyone|anybody|happening|mira\w*|busca\w*|donde|encuentra\w*|muestra\w*|ves|hay)\b")
HERE = re.compile(r"\b(?:minhas? (?:mao|maos|camisa|roupa|cara|cabeca)|meu (?:rosto|cabelo|oculos)|na mao|em mim|me ve|estou (?:segurando|usando|vestindo|mostrando)|my (?:hand|face|shirt)|mi (?:mano|cara))\b")
ASK = (
    "Você decide para quais câmeras de uma casa o assistente Domus deve olhar antes de responder. Responda só com o JSON.\n"
    "Câmeras:\n{cameras}\n{last}"
    "look:\n"
    "- some: a fala cita uma câmera, um cômodo ou um lugar que alguma delas mostra, ou continua o assunto da última câmera olhada. A fala vem de um microfone: um nome de som parecido com o de uma câmera é ela.\n"
    "- all: quer achar alguém, um bicho ou uma coisa sem dizer onde, mesmo algo que ela perdeu ou largou em algum lugar, saber quem está em casa, se está tudo bem na casa ou o que acontece nela, ou cita um lugar que nenhuma câmera tem no nome.\n"
    "- here: fala do que está na frente de quem conversa: ela mesma, o que veste, segura ou mostra, ou “o que você está vendo” sem dizer onde.\n"
    "- none: não precisa ver nada: assunto geral, internet, pergunta sobre rotinas, conversa ou lembrança do que já passou.\n"
    "cameras: em some, os números delas; senão vazio.")
SCHEMA = {
    "type": "object",
    "properties": {"look": {"type": "string", "enum": ["some", "all", "here", "none"]}, "cameras": {"type": "array", "items": {"type": "integer"}}},
    "required": ["look", "cameras"],
}
SAY = {
    "pt-BR": dict(all="Estou avaliando as câmeras. Isso pode levar alguns segundos.", one="Um momento, estou vendo a câmera {name}. Pode demorar alguns segundos."),
    "en-US": dict(all="I'm checking the cameras. This may take a few seconds.", one="One moment, I'm checking the {name} camera. It may take a few seconds."),
    "es-ES": dict(all="Estoy revisando las cámaras. Puede tardar unos segundos.", one="Un momento, estoy viendo la cámara {name}. Puede tardar unos segundos."),
}
COMMON = {"camera", "cameras", "webcam", "interna", "interno", "externa", "externo", "casa", "ip"}


def cited(question, names):
    """Câmeras citadas pelo nome ou cômodo. names: id → nome e cômodo. “Quinta” serve a “quintal” quando se pede para olhar, menos em “quinta-feira”."""
    plain = policy.norm(question)
    asked = policy.words(question)
    own = {c: policy.words(n) - COMMON or policy.words(n) for c, n in names.items()}
    found = [c for c, w in own.items() if w & asked]
    if found or not LOOK.search(plain):
        return found
    loose = [w for w in policy.words(re.sub(r"\b(?:segunda|terca|quarta|quinta|sexta) (?:feira|que vem|de manha|a noite)\b", " ", plain)) if len(w) >= 5]
    return [c for c, w in own.items() if any(len(x) >= 5 and difflib.SequenceMatcher(None, x, y).ratio() >= 0.83 for x in w for y in loose)]


def instructions(names, last=()):
    listed = list(names)
    return ASK.format(cameras="\n".join(f"{i}. {names[c]}" for i, c in enumerate(listed, 1)),
                      last=f"Última câmera olhada, há pouco: {', '.join(str(listed.index(c) + 1) for c in last if c in listed)}.\n" if last else "")


def parse(text, names):
    """("some" | "all" | "here" | "none", ids). Na dúvida, "here": segue com a imagem que o painel já mandou."""
    try:
        found = json.loads(re.search(r"\{.*\}", text, re.S)[0])
        listed, look = list(names), found["look"]
        chosen = [listed[i - 1] for i in dict.fromkeys(found.get("cameras") or []) if isinstance(i, int) and 0 < i <= len(listed)]
    except (TypeError, ValueError, KeyError, AttributeError):
        return "here", []
    return ("all", []) if look == "some" and not chosen else (look if look in ("some", "all", "none") else "here", chosen if look == "some" else [])
