"""Decisões determinísticas da ponte: rota, câmera e alvo. Sem rede e sem modelo.

A fala só escolhe entre itens já cadastrados. Ela nunca vira URL, serviço ou entity_id.
"""

import re
import unicodedata
from dataclasses import dataclass

import idiomas
from models import SWITCHABLE, Camera, Entity, Terminal


@dataclass
class Decision:
    kind: str  # ask | camera | state | action | result | cancel | say
    speech: str = ""
    question: str = ""
    camera: Camera | None = None
    entity: Entity | None = None
    on: bool = False
    reuse: bool = False
    refused: bool = False
    # Preenchido quando a resposta é uma pergunta de volta: (tipo, dados) para o próximo turno.
    waiting: tuple | None = None


def norm(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(ch for ch in plain if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", plain).split())


ROOMS = (
    "sala|cozinha|garagem|quarto|banheiro|corredor|varanda|quintal|jardim|portao|entrada"
    "|escritorio|piscina|lavanderia|sacada|porao|sotao|hall"
)
PLACE = re.compile(rf"\b(?:na|no|da|do|em|pela|pelo|a|o) ({ROOMS})\b")
NAMED_CAMERA = re.compile(r"\bcamera (?:da|do|de|das|dos) ([a-z0-9]+)")
# Depois de "na/no/em", não são cômodos: a pergunta vale para a câmera do terminal.
NOT_PLACE = set(
    "camera cameras imagem foto cena quadro video tela momento casa local ambiente comodo lugar"
    " area frente fundo lado canto meio centro cima baixo volta mesa cadeira chao parede porta"
    " janela minha meu sua seu nossa nosso essa esse esta este aquela aquele uma um algum alguma".split()
)
RESULT = re.compile(r"^(?:qual (?:e )?o |consulte o |ver o )?resultado$")
CANCEL = re.compile(r"^(?:cancelar?|cancele|pare|deixa pra la|esquece)$")
CLOUD = re.compile(
    r"\b(?:envi\w+|mand\w+|us\w+|sub\w+|compartilh\w+)\b.*\b(?:gemini|google|nuvem|openai|chatgpt|internet)\b"
)
AGAIN = re.compile(r"^(?:e )?agora$|^(?:olhe|veja|verifique) de novo$|^de novo$")
SAME = re.compile(
    r"\b(?:mesma|ultima|essa|nessa|dessa|nesta|desta|naquela) (?:foto|imagem)\b|\b(?:foto|imagem) anterior\b"
)
# Como as pessoas começam a frase ao falar: "certo, é, liga a luz". Nada aqui nega, pergunta nem condiciona.
SPOKEN = re.compile(
    r"^(?:(?:certo|entao|ta|tah|ta bom|ta certo|tudo bem|bom|beleza|blz|ok|okay|isso|sim|pronto|legal|otimo|perfeito|show|ah|eh|e|hum|hm|ne|ai|agora"
    r"|(?:mas |ja )?(?:eu )?(?:disse|falei|pedi|mandei)(?: (?:pra|para|que e pra))?(?: (?:voce|vc))?"
    r"|olha|olhe|escuta|escute|obrigad[ao]|valeu|domus|dominus|adomus|pro|por favor|oi|ola|ei"
    r"|well|alright|right|so|yes|yeah|great|thanks|thank you|um|uh|bueno|vale|vale pues|pues|si|gracias|listo|oye|mira) )+")
POLITE = (
    # Só palavras de pedido. "Não", "como", "quanto" e "quando" ficam de fora: não são ordens.
    r"^(?:(?:por favor|oi|ola|ei|domus|voce|vc|pode|podia|poderia|consegue|eu|quero|queria|gostaria|preciso|precisava"
    r"|vamos|vai|que|de|da pra|da para|tem como|agora|entao|ai|e|bom dia|boa tarde|boa noite|pra mim|para mim) )*"
)
SWITCH = re.compile(
    POLITE + r"(ligue|liga|ligar|acenda|acende|acender|ative|ativar|ligasse|acendesse"
    r"|desligue|desliga|desligar|apague|apaga|apagar|desative|desativar|desligasse|apagasse)\b(.*)"
)
OFF = ("desl", "apag", "desat")
FORBIDDEN = re.compile(
    POLITE + r"(?:abra|abre|abrir|feche|fecha|fechar|tranque|tranca|trancar|destranque"
    r"|destranca|destrancar|arme|armar|desarme|desarmar)\b"
)
STATE = re.compile(
    r"\b(?:ligad[ao]s?|desligad[ao]s?|aces[ao]s?|apagad[ao]s?|estado|status|temperatura|umidade|abert[ao]|fechad[ao])\b"
)
LOOK = re.compile(
    r"\b(?:na|nas|pela|pelas|da|das) cameras?\b|\bcamera (?:da|do|de)\b"
    r"|\b(?:verifique|olhe|olha|veja|descreva|confira) (?:a|as|na|nas) cameras?\b"
    r"|\bo que (?:voce |vc )?(?:ve|enxerga|esta vendo|consegue ver)\b"
    r"|\b(?:tem|ha|existe) (?:alguem|alguma pessoa|gente)\b|\bquantas pessoas\b"
    r"|\bdescreva (?:a|o) (?:cena|ambiente|local)\b|\bna imagem\b|\bnesta cena\b"
)
NOT_LOOK = re.compile(
    r"\b(?:preco|custa|comprar|como funciona|o que e uma?|quem inventou)\b"
)
PRESENCE = re.compile(
    r"\b(?:tem|ha|existe|quantos|quantas|como esta|onde esta|descreva|veja|olhe)\b"
)
NO_TERMINAL = "Este terminal ainda não foi autorizado no painel do Domus."


def says(phrase: str, q: str) -> bool:
    p = norm(phrase)
    return bool(p) and re.search(rf"\b{re.escape(p)}\b", q) is not None


def pick(items, q):
    """Itens citados na fala. Nome e cômodo juntos restringem; um só basta."""
    by_name = [i for i in items if says(i.name, q)]
    by_room = [i for i in items if i.room and says(i.room, q)]
    both = [i for i in by_name if i in by_room]
    return both or by_name or by_room


def unknown_place(items, q):
    """Cômodo citado que nenhum item atende. Evita responder por outro lugar."""
    known = " ".join(norm(i.name + " " + i.room) for i in items).split()
    for place in PLACE.findall(q):
        if place not in known:
            return place
    return None


def choices(items):
    names = [f"{i.name} ({i.room})" if i.room else i.name for i in items[:4]]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " ou " + names[-1]


def resolve_camera(q, terminal, cameras, camera_id="", question=""):
    """Escolhe entre as câmeras do terminal ou explica por que não há escolha."""
    allowed = [c for c in cameras if c.id in terminal.cameras] if terminal else []
    if not terminal or not terminal.camera or not allowed:
        return Decision(
            "say", "Este terminal não tem câmera autorizada.", refused=True
        )
    cited = pick(cameras, q)
    missing = unknown_place(cameras, q)
    if not missing and not cited:
        named = NAMED_CAMERA.search(q) or re.search(
            r"\b(?:ve|enxerga|vendo|alguem|gente|pessoas) (?:no|na|em) ([a-z0-9]+)", q
        )
        if named and named.group(1) not in NOT_PLACE:
            missing = named.group(1)
    if missing:
        return Decision(
            "say",
            f"Não há câmera cadastrada para {missing}. Não consultei outra câmera.",
            refused=True,
        )
    if camera_id and cited and camera_id not in {c.id for c in cited}:
        return Decision("say", "A câmera indicada não corresponde ao local pedido.", refused=True)
    if camera_id:
        match = [c for c in allowed if c.id == camera_id]
        if not match:
            return Decision(
                "say", "Essa câmera não está disponível neste terminal.", refused=True
            )
        return Decision("camera", question=question, camera=match[0])
    if cited:
        options = [c for c in cited if c in allowed]
        if not options:
            return Decision(
                "say", "Este terminal não pode consultar essa câmera.", refused=True
            )
    else:
        options = allowed
        if len(options) > 1 and terminal.room:
            here = [c for c in options if norm(c.room) == norm(terminal.room)]
            options = here or options
    if len(options) > 1:
        return Decision(
            "say",
            f"Qual câmera devo consultar: {choices(options)}?",
            waiting=("camera", [c.id for c in options], question),
        )
    return Decision("camera", question=question, camera=options[0])


def spoken_target(match):
    """O que vem depois do verbo, sem palavras de cortesia."""
    target = re.sub(r"\b(?:pra mim|para mim|por favor|agora|aqui|ai|meu|minha|domus|obrigad[ao])\b", " ", match.group(2))
    return " ".join(target.split())


def is_light(item):
    return item.entity_id.startswith("light.") or bool(set(norm(item.name).split()) & set(idiomas.LIGHTS))


# Ligação entre palavras. "E", "and" e "y" ficam de fora de propósito: dois alvos não são um.
LINKS = set("a o as os da do das dos de na no nas nos em the of in la el las los del en".split())


def words(text):
    """Palavras que identificam um alvo. “Canal2” e “canal 2” são iguais."""
    return set(re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", " ", norm(text)).split()) - LINKS


def fits(target, item):
    """Todas as palavras ditas são deste aparelho, e ao menos uma não é só o lugar. “Luz do escritório” serve a “Interruptor escritório Luz”."""
    asked, own = words(target), words(item.name + " " + item.room)
    if is_light(item):
        own |= set(idiomas.LIGHTS)
    return bool(asked) and asked <= own and any(not PLACE.fullmatch("na " + w) for w in asked - words(item.room))


def resolve_action(q, terminal, entities, enabled, on, question):
    allowed = [
        e
        for e in entities
        if e.actions and e.entity_id.split(".")[0] in SWITCHABLE
    ]
    if not (enabled and terminal and terminal.actions):
        return Decision(
            "say",
            "Não controlo dispositivos por este terminal. Use a Alexa ou o Home Assistant.",
            refused=True,
        )
    # Aceita apenas um alvo completo. Citar o cômodo de uma luz não autoriza
    # ligar um aparelho diferente, nem executar parte de um comando composto.
    target = spoken_target(SWITCH.match(q))
    target = re.sub(r"^(?:a|o|as|os) ", "", target)
    options = []
    for item in allowed:
        name, room = norm(item.name), norm(item.room)
        names = {name}
        if is_light(item):
            names.update(idiomas.LIGHTS)
        if room:
            names.update(f"{n}{prep}{room}" for n in tuple(names) for prep in (" ", " da ", " do ", " na ", " no ", *idiomas.JOINS))
            names.update([f"{room} {n}" for n in tuple(names) if room not in n])
        if target and target in names:
            options.append(item)
    options = options or [item for item in allowed if fits(target, item)]
    if not options or re.search(r"\b(?:tudo|todos|todas)\b", q):
        return Decision(
            "say", "Não encontrei esse dispositivo entre os permitidos.", refused=True
        )
    if len(options) > 1:
        return Decision(
            "say",
            f"Qual dispositivo: {choices(options)}?",
            waiting=("action", [e.entity_id for e in options], on),
        )
    return Decision("action", question=question, entity=options[0], on=on)


def answer_waiting(q, waiting, terminal, cameras, entities, enabled):
    """Resposta a uma pergunta de esclarecimento. None se a fala mudou de assunto."""
    kind, ids, extra = waiting
    if kind == "camera":
        found = pick([c for c in cameras if c.id in ids], q)
        if len(found) == 1:
            return resolve_camera(q, terminal, cameras, found[0].id, extra)
    elif enabled and terminal and terminal.actions:
        # Só uma resposta curta identifica o alvo. Uma nova ordem volta ao roteador.
        target = re.sub(r"^(?:(?:a|o|da|do|na|no) )+", "", q)
        usable = [e for e in entities if e.entity_id in ids and e.actions and e.entity_id.split(".")[0] in SWITCHABLE]
        found = [e for e in usable if target and target in (norm(e.name), norm(e.room))] or [e for e in usable if fits(target, e)]
        if len(found) == 1:
            return Decision("action", question=q, entity=found[0], on=extra)
    return None


PANEL = Terminal(id="painel", name="Painel", entities=True, actions=True)


# Fala que só faz sentido com o que veio antes: "agora desliga", "liga ela de novo", "ela está acesa?".
IT = r"(?:a|o|as|os|ela|ele|elas|eles|isso|essa|esse|essa luz|esse aparelho)"
SAME_DEVICE = re.compile(rf"^(?:{IT})?(?: ?(?:de novo|novamente|outra vez|tambem))*$")
SAME_STATE = re.compile(rf"^(?:e |agora |mas |entao )*(?:{IT} )?(?:esta|ta|ficou|continua) (?:mesmo )?(?:ligad|desligad|aces|apagad)[ao]s?(?: agora| mesmo)?$")


def panel(question, entities, enabled, waiting, last="", language="pt-BR"):
    """Ordem ou consulta de aparelho feita no painel, nos três idiomas. None: é uma pergunta comum, vai para o modelo.

    last é o entity_id do último aparelho citado nesta conversa.
    """

    def tell(key, items=(), **more):
        speech = idiomas.say(language, key, names=choices(items) if items else "")
        return Decision("say", speech, refused="waiting" not in more, **more)

    q = SPOKEN.sub("", norm(question) + " ").strip() or norm(question)
    q = re.sub(r"^desliza\b", "desliga", q)  # erro comum da transcrição
    q = idiomas.portuguese(q)
    # "Ligou a luz?" pergunta pelo estado; não é ordem.
    q = re.sub(r"^(?:(?:voce|vc|ja) )*(?:ligou|acendeu|desligou|apagou)\b ?(.*)$", lambda m: f"{m[1] or 'ela'} esta ligada", q)
    if waiting and (found := answer_waiting(idiomas.target(q), waiting, PANEL, [], entities, enabled)):
        return found
    if FORBIDDEN.match(q + " "):
        return tell("forbidden")
    if m := SWITCH.match(q):
        usable = [e for e in entities if e.actions]
        if not usable:
            return tell("none")
        if not enabled:
            return tell("disabled")
        on = not m.group(1).startswith(OFF)
        if SAME_DEVICE.match(spoken_target(m)):
            same = [e for e in usable if e.entity_id == last]
            if same:
                return Decision("action", question=question, entity=same[0], on=on)
            return tell("which", usable, waiting=("action", [e.entity_id for e in usable], on))
        found = resolve_action(q, PANEL, entities, enabled, on, question)
        if found.waiting:
            return tell("which", [e for e in usable if e.entity_id in found.waiting[1]], waiting=found.waiting)
        return tell("missing", usable) if found.refused else found
    if STATE.search(q):
        found = pick(entities, q)
        if not found and set(q.split()) & set(idiomas.LIGHTS):
            found = [e for e in entities if is_light(e)]
        if len(found) > 1:
            return tell("repeat", found)
        if found:
            return Decision("state", entity=found[0])
    if SAME_STATE.match(q) and (same := [e for e in entities if e.entity_id == last]):
        return Decision("state", entity=same[0])
    return None


def decide(question, terminal, cameras, entities, ctx, *, action="auto", camera_id="", actions=False):
    q = norm(question)
    if action == "camera":
        return resolve_camera(q, terminal, cameras, camera_id, question)
    if action == "auto":
        if RESULT.match(q):
            return Decision("result")
        if CANCEL.match(q):
            return Decision("cancel")
        if ctx.get("waiting"):
            found = answer_waiting(
                q, ctx["waiting"], terminal, cameras, entities, actions
            )
            if found:
                return found
        if CLOUD.search(q) and re.search(r"\b(?:foto|imagem|camera|quadro|isso|video)\b", q):
            return Decision(
                "say",
                "Não envio imagens por comando de voz. O provedor é escolhido no painel.",
                refused=True,
            )
        if AGAIN.match(q):
            if not ctx.get("camera"):
                return Decision("say", "Não há consulta de câmera recente nesta conversa.")
            return resolve_camera(q, terminal, cameras, ctx["camera"], ctx["question"])
        if SAME.search(q):
            if not ctx.get("frame"):
                return Decision(
                    "say", "A foto anterior expirou. Peça uma nova consulta à câmera."
                )
            found = resolve_camera(q, terminal, cameras, ctx["camera"], question)
            found.reuse = found.kind == "camera"
            return found
        if FORBIDDEN.match(q):
            return Decision(
                "say",
                "Portas, portões, fechaduras e alarmes estão fora do meu alcance.",
                refused=True,
            )
        if m := SWITCH.match(q):
            return resolve_action(
                q, terminal, entities, actions, not m.group(1).startswith(OFF), question
            )
        if STATE.search(q) and (found := pick(entities, q)):
            if not (terminal and terminal.entities):
                return Decision(
                    "say", "Este terminal não pode consultar dispositivos.", refused=True
                )
            if len(found) > 1:
                return Decision("say", f"Qual deles: {choices(found)}? Repita com o nome.")
            return Decision("state", entity=found[0])
        looks = LOOK.search(q) and not NOT_LOOK.search(q)
        if looks or (PRESENCE.search(q) and pick(cameras, q)):
            return resolve_camera(q, terminal, cameras, camera_id, question)
    if terminal and not terminal.ask:
        return Decision("say", "Perguntas gerais estão desativadas aqui.", refused=True)
    return Decision("ask", question=question)
