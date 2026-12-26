"""Conversa com o Home Assistant para configurar sem abrir o site dele: conta, acesso, integrações e aparelhos.

As senhas digitadas aqui passam direto ao Home Assistant. Não são guardadas, registradas nem enviadas a outro lugar.
"""

import json
import re

import httpx
import websockets

import policy
from faces import Problem

# Tomadas com estes nomes não vêm marcadas: desligar ou ligar sem ver pode ser perigoso.
CAREFUL = re.compile(
    r"\b(?:portao|portoes|porta|garagem|fechadura|alarme|sirene|cerca|bomba|aquecedor|chuveiro|forno|fogao|caldeira|geladeira|freezer"
    r"|gate|door|garage|lock|alarm|siren|fence|pump|heater|shower|oven|stove|boiler|fridge|porton|puerta|cerradura|alarma|calentador|horno|nevera)\b")
# Descobertas que o Home Assistant fez sozinho.
DISCOVERED = {"zeroconf", "ssdp", "dhcp", "homekit", "bluetooth", "discovery", "integration_discovery", "usb", "mqtt", "hassio", "hardware"}
SKIP = {"go2rtc", "thread", "met", "radio_browser", "backup", "hassio", "shopping_list", "google_translate"}
DOMAIN = r"^[a-z0-9_]{2,60}$"
FLOW = r"^[A-Za-z0-9_-]{8,64}$"


def offline():
    raise Problem("offline", "O Home Assistant não respondeu. Confira se ele está ligado.", 502)


async def call(url, method, path, token="", timeout=20, **body):
    """(código, resposta) de uma rota do Home Assistant."""
    try:
        async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
            r = await client.request(method, url + path, headers={"Authorization": "Bearer " + token} if token else None, **body)
    except httpx.HTTPError:
        offline()
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, None


async def ws(url, token, *commands):
    """Resultado de cada comando do WebSocket, ou None se o Home Assistant recusou aquele comando."""
    try:
        async with websockets.connect(url.replace("http", "ws", 1) + "/api/websocket", max_size=2**25, open_timeout=10, proxy=None) as link:
            await link.recv()
            await link.send(json.dumps({"type": "auth", "access_token": token}))
            if json.loads(await link.recv())["type"] != "auth_ok":
                raise Problem("ha_token", "O Home Assistant não aceita mais este acesso. Conecte de novo.", 409)
            for i, command in enumerate(commands, 1):
                await link.send(json.dumps({"id": i, **command}))
            found = {}
            while len(found) < len(commands):
                m = json.loads(await link.recv())
                if m.get("type") == "result":
                    found[m["id"]] = m["result"] if m["success"] else None
            return [found[i] for i in range(1, len(commands) + 1)]
    except (OSError, TimeoutError, websockets.WebSocketException):
        offline()


async def status(url, token):
    """off, new (sem conta), login (falta o acesso do Domus) ou ready."""
    try:
        code, steps = await call(url, "GET", "/api/onboarding", timeout=4)
        if code == 200 and isinstance(steps, list) and any(s.get("step") == "user" and not s.get("done") for s in steps):
            return dict(state="new")
        if code != 200:
            code, found = await call(url, "GET", "/auth/providers", timeout=4)
            if code != 200 or "providers" not in (found or {}):
                return dict(state="off")
        if token:
            code, config = await call(url, "GET", "/api/config", token, timeout=6)
            if code == 200:
                return dict(state="ready", version=config.get("version", ""), name=config.get("location_name", ""))
    except Problem:
        return dict(state="off")
    return dict(state="login")


async def _token(url, client_id, code):
    status_code, found = await call(url, "POST", "/auth/token", data=dict(grant_type="authorization_code", code=code, client_id=client_id))
    if status_code != 200:
        raise Problem("ha_login", "O Home Assistant não confirmou a entrada. Tente de novo.", 409)
    return found


async def lasting(url, client_id, code):
    """Troca o código da entrada por um acesso próprio do Domus, que aparece no perfil da pessoa e pode ser revogado lá."""
    found = await _token(url, client_id, code)
    access = found["access_token"]
    for name in ("DomusMind", "DomusMind " + code[-6:]):  # o Home Assistant não aceita nome repetido
        (made,) = await ws(url, access, {"type": "auth/long_lived_access_token", "client_name": name, "lifespan": 3650})
        if made:
            await call(url, "POST", "/auth/revoke", data=dict(token=found["refresh_token"]))
            return made
    raise Problem("ha_login", "O Home Assistant não criou o acesso. Tente de novo.", 409)


async def create(url, client_id, name, username, password, language, time_zone):
    """Primeira configuração: cria a conta de dono e conclui as etapas. Só funciona em um Home Assistant sem conta."""
    code, made = await call(url, "POST", "/api/onboarding/users", timeout=60, json=dict(
        client_id=client_id, name=name, username=username, password=password, language=language))
    if code != 200:
        raise Problem("ha_exists", "Este Home Assistant já tem uma conta. Use “Entrar no Home Assistant”.", 409)
    token = await lasting(url, client_id, made["auth_code"])
    await ws(url, token, {"type": "config/core/update", "time_zone": time_zone, "language": language, "unit_system": "metric"})
    for step in ("core_config", "analytics"):  # não envia estatísticas: só conclui a etapa
        await call(url, "POST", "/api/onboarding/" + step, token, timeout=90, json={})
    await call(url, "POST", "/api/onboarding/integration", token, json=dict(client_id=client_id, redirect_uri=client_id))
    return token


# ── Aparelhos ─────────────────────────────────────────────────────────────────

async def devices(url, token):
    """Luzes e tomadas do Home Assistant, com o cômodo de lá. Ficam de fora as ocultas e as que são só ajuste de um aparelho."""
    areas, owners, entities, states = await ws(
        url, token, {"type": "config/area_registry/list"}, {"type": "config/device_registry/list"},
        {"type": "config/entity_registry/list"}, {"type": "get_states"})
    areas = {a["area_id"]: a["name"] for a in areas or []}
    owners = {d["id"]: d for d in owners or []}
    entities = {e["entity_id"]: e for e in entities or []}
    found = []
    for state in states or []:
        entity_id = state["entity_id"]
        domain, known = entity_id.split(".")[0], entities.get(entity_id, {})
        if domain not in policy.SWITCHABLE or known.get("entity_category") or known.get("hidden_by") or known.get("disabled_by"):
            continue
        owner = owners.get(known.get("device_id"), {})
        name = str(state.get("attributes", {}).get("friendly_name") or entity_id)[:60].strip()
        # Sem cômodo no Home Assistant, aproveita o que estiver no nome: "Interruptor escritório Luz".
        place = next((w for w in name.split() if policy.PLACE.fullmatch("na " + policy.norm(w))), "")
        found.append(dict(
            entity_id=entity_id, name=name, room=(areas.get(known.get("area_id") or owner.get("area_id")) or place[:1].upper() + place[1:])[:60],
            brand=str(owner.get("manufacturer") or "")[:40], state=str(state.get("state"))[:30],
            careful=domain == "switch" and bool(CAREFUL.search(policy.norm(name + " " + entity_id.replace("_", " ").replace(".", " ")))),
        ))
    return sorted(found, key=lambda d: (d["room"], d["name"]))[:200]


async def waiting(url, token, language):
    """O que o Home Assistant descobriu e ainda não foi adicionado."""
    (flows,) = await ws(url, token, {"type": "config_entries/flow/progress"})
    flows = [f for f in flows or [] if f.get("context", {}).get("source") in DISCOVERED and f["handler"] not in SKIP][:40]
    words = await translations(url, token, language, sorted({f["handler"] for f in flows}))
    return [dict(
        flow_id=f["flow_id"], domain=f["handler"], brand=words.get(f"component.{f['handler']}.title") or f["handler"],
        name=str(f["context"].get("title_placeholders", {}).get("name") or "")[:60],
    ) for f in flows]


# ── Adicionar uma marca ───────────────────────────────────────────────────────

async def translations(url, token, language, domains):
    if not domains:
        return {}
    language = {"es-ES": "es", "en-US": "en"}.get(language, language)
    found = await ws(url, token, *({"type": "frontend/get_translations", "language": language, "category": c, "integration": domains}
                                   for c in ("config", "title")))
    return {k: v for part in found for k, v in ((part or {}).get("resources") or {}).items()}


def plain(text, values=None):
    """Tira a formatação e preenche os marcadores. O texto vem de integrações de terceiros: é só texto, nunca HTML."""
    text = re.sub(r"\{(\w+)\}", lambda m: str((values or {}).get(m[1], "")), str(text or ""))
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", re.sub(r"<[^>]+>", "", text))
    return " ".join(re.sub(r"[*`#]+", "", text).split())[:600]


def _options(raw):
    if isinstance(raw, dict):
        return [[str(k), str(v)] for k, v in raw.items()]
    return [[str(o.get("value")), str(o.get("label"))] if isinstance(o, dict) else [str(o[0]), str(o[1])] if isinstance(o, (list, tuple))
            else [str(o), str(o)] for o in raw or []]


def field(raw, label):
    """Campo do formulário em um dos tipos que a tela desenha, ou "other"."""
    name, selector, kind, extra = raw.get("name", ""), raw.get("selector") or {}, "other", {}
    simple = {"string": "text", "integer": "number", "float": "number", "positive_int": "number", "boolean": "checkbox"}
    if (t := raw.get("type")) in simple:
        kind = simple[t]
    elif t in ("select", "multi_select"):
        kind, extra = "select" if t == "select" else "many", dict(options=_options(raw.get("options")))
    elif "text" in selector:
        kind = "password" if (selector["text"] or {}).get("type") == "password" else "text"
    elif "boolean" in selector:
        kind = "checkbox"
    elif "number" in selector:
        kind = "number"
    elif "select" in selector:
        kind = "many" if selector["select"].get("multiple") else "select"
        extra = dict(options=_options(selector["select"].get("options")))
    elif "country" in selector and selector["country"] and selector["country"].get("countries"):
        kind, extra = "select", dict(options=[[c, c] for c in selector["country"]["countries"]])
    if kind == "text" and re.search(r"passw|secret|token|api_?key|pin$", name):
        kind = "password"
    value = raw.get("default", (raw.get("description") or {}).get("suggested_value"))
    return dict(name=name, label=label or name.replace("_", " "), type=kind, required=bool(raw.get("required")),
                value=value if isinstance(value, (str, int, float, bool, list)) and kind != "password" else None, **extra)


async def shape(url, token, language, raw):
    """Etapa da integração em um formato pequeno: form, menu, done, stop, link ou wait."""
    domain, flow_id, kind = raw.get("handler", ""), raw.get("flow_id", ""), raw.get("type")
    words = await translations(url, token, language, [domain]) if re.match(DOMAIN, str(domain)) else {}
    values, base, step = raw.get("description_placeholders"), f"component.{domain}.config.", raw.get("step_id")
    say = lambda key: words.get(base + key, "")
    result = dict(flow_id=flow_id, domain=domain, brand=words.get(f"component.{domain}.title") or domain)
    if kind == "create_entry":
        return dict(result, kind="done", text=plain(raw.get("title")))
    if kind == "abort":
        reason = raw.get("reason", "")
        return dict(result, kind="stop", reason=reason, text=plain(say("abort." + reason), values) or reason)
    result.update(title=plain(say(f"step.{step}.title"), values), text=plain(say(f"step.{step}.description"), values))
    if kind == "form":
        fields = [field(f, plain(say(f"step.{step}.data.{f.get('name')}"))) for f in raw.get("data_schema") or []]
        errors = {k: plain(say("error." + str(v)), values) or str(v) for k, v in (raw.get("errors") or {}).items()}
        # Campo que a tela não sabe desenhar só impede se for obrigatório e sem valor.
        blocked = any(f["type"] == "other" and f["required"] and f["value"] is None for f in fields)
        return dict(result, kind="link" if blocked else "form", errors=errors, fields=[f for f in fields if f["type"] != "other"])
    if kind == "menu":
        options = raw.get("menu_options") or []
        pairs = options.items() if isinstance(options, dict) else ((o, say(f"step.{step}.menu_options.{o}")) for o in options)
        return dict(result, kind="menu", options=[[k, plain(v) or k.replace("_", " ")] for k, v in pairs])
    return dict(result, kind="wait" if kind in ("progress", "progress_done", "external_done") else "link")


def _checked(code, raw):
    if code == 404:
        raise Problem("not_found", "O Home Assistant não tem esta integração, ou o pedido expirou. Comece de novo.", 404)
    if code == 400 and isinstance(raw, dict) and raw.get("errors"):
        raise Problem("ha_form", "O Home Assistant recusou os dados. Confira os campos.", 422)
    if code == 401:
        raise Problem("ha_token", "Entre no Home Assistant com uma conta de administrador e conecte de novo.", 409)
    if code != 200 or not isinstance(raw, dict):
        raise Problem("ha_flow", "O Home Assistant não conseguiu continuar. Tente de novo.", 502)
    return raw


async def begin(url, token, language, domain):
    return await shape(url, token, language, _checked(*await call(
        url, "POST", "/api/config/config_entries/flow", token, timeout=60, json=dict(handler=domain, show_advanced_options=False))))


async def look(url, token, language, flow_id):
    return await shape(url, token, language, _checked(*await call(url, "GET", "/api/config/config_entries/flow/" + flow_id, token)))


async def answer(url, token, language, flow_id, data):
    return await shape(url, token, language, _checked(*await call(
        url, "POST", "/api/config/config_entries/flow/" + flow_id, token, timeout=90, json=data)))


async def cancel(url, token, flow_id):
    await call(url, "DELETE", "/api/config/config_entries/flow/" + flow_id, token)
