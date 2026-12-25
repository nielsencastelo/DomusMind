"""Sugestões de automação por regras fixas. Aprovar não executa: o resultado é uma simulação ou um arquivo para revisar.

A origem é só o cadastro de cômodos e aparelhos. Texto de câmera, histórico, memória ou modelo não chega aqui.
"""

import json
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import Principal
from app.core.errors import ApiError
from app.core.settings import settings
from app.models.db_models import Device, Proposal, Room
from app.services import ha_reader
from app.services.history_query import norm

VALID = timedelta(days=30)
SERVICES = {"light.turn_off", "light.turn_on", "switch.turn_off", "switch.turn_on"}
TRIGGERS = {"sunrise", "sunset"}
OUTDOOR = set(
    "quintal jardim varanda externa externo externas area_externa fachada frente fundos patio terraco piscina calcada"
    " garden yard backyard porch outdoor outside patio exterior terraza".split()
)


def now() -> datetime:
    return datetime.now(timezone.utc)


async def lights(db: AsyncSession, home: str) -> list[dict]:
    """Luzes do cadastro: é a lista fechada do que uma sugestão pode citar."""
    if home != settings.events_home:
        return []
    rows = await db.execute(select(Device, Room).join(Room).where(Device.device_type == "light").order_by(Device.entity_id))
    return [
        dict(entity_id=d.entity_id, name=d.name, area=r.name, shown_area=r.friendly_name or r.name, domain=d.domain)
        for d, r in rows
    ]


def allowed(rule: dict, known: list[dict]) -> bool:
    """Política: só acender ou apagar luzes cadastradas, por nascer ou pôr do sol."""
    entities = {d["entity_id"]: d["domain"] for d in known}
    return bool(rule["actions"]) and rule["trigger"]["type"] in TRIGGERS and all(
        a["service"] in SERVICES and a["entities"] and all(
            ha_reader.ENTITY.fullmatch(e) and entities.get(e) == a["service"].split(".")[0] == e.split(".")[0] for e in a["entities"]
        ) for a in rule["actions"]
    ) and {c["entity_id"] for c in rule["conditions"]} <= set(entities)


def outdoor(known: list[dict]) -> list[dict]:
    return [
        d for d in known
        if OUTDOOR & set(norm(f"{d['area'].replace('_', ' ')} {d['shown_area']} {d['name']}").split())
        and d["domain"] in ("light", "switch") and d["entity_id"].startswith(d["domain"] + ".")
    ]


def outdoor_rule(known: list[dict], title: str, trigger: str, now_is: str, action: str) -> dict | None:
    outside = outdoor(known)
    if not outside:
        return None
    return dict(
        title=title,
        trigger=dict(type=trigger),
        conditions=[dict(entity_id=d["entity_id"], state=now_is) for d in outside],
        actions=[
            dict(service=f"{domain}.{action}", entities=[d["entity_id"] for d in outside if d["domain"] == domain])
            for domain in ("light", "switch") if any(d["domain"] == domain for d in outside)
        ],
        devices=[dict(entity_id=d["entity_id"], name=d["name"], area=d["shown_area"]) for d in outside],
    )


def dawn_rule(known: list[dict]) -> dict | None:
    return outdoor_rule(known, "Apagar a iluminação externa ao amanhecer", "sunrise", "on", "turn_off")


def dusk_rule(known: list[dict]) -> dict | None:
    return outdoor_rule(known, "Acender a iluminação externa ao anoitecer", "sunset", "off", "turn_on")


RULES = {
    "outdoor-off-at-sunrise": (dawn_rule, "{0} luz(es) em área externa no cadastro. Com luz do dia, acesas só gastam energia."),
    "outdoor-on-at-sunset": (dusk_rule, "{0} luz(es) em área externa no cadastro. Acesas ao anoitecer, iluminam a chegada."),
}


async def suggest(db: AsyncSession, home: str) -> None:
    known = await lights(db, home)
    for key, (make, reason) in RULES.items():
        rule = make(known)
        await _offer(db, home, key, known, rule, reason.format(len(rule["devices"])) if rule else "")


async def _offer(db: AsyncSession, home: str, key: str, known: list[dict], rule: dict | None, reason: str) -> None:
    """Cria ou atualiza. Mudou o cadastro: nova versão, que precisa de nova decisão. Recusada e igual: não insiste."""
    at = now()
    row = (await db.execute(select(Proposal).where(Proposal.home == home, Proposal.key == key).with_for_update())).scalar_one_or_none()
    if rule is None or not allowed(rule, known):
        if row and row.state in ("pending", "approved"):
            row.state = "expired"
        await db.commit()
        return
    if row is None:
        await db.execute(insert(Proposal).values(
            id=uuid.uuid4(), home=home, key=key, version=1, state="pending", rule=rule, reason=reason,
            valid_until=at + VALID, created_at=at,
        ).on_conflict_do_nothing(constraint="uq_proposals_key"))
    elif row.rule != rule or shown_state(row) == "expired":
        row.rule, row.reason, row.state, row.version = rule, reason, "pending", row.version + 1
        row.valid_until, row.created_at, row.decided_at, row.decided_by = at + VALID, at, None, None
    await db.commit()


def shown_state(row: Proposal) -> str:
    return "expired" if row.state == "pending" and row.valid_until <= now() else row.state


async def list_all(db: AsyncSession, home: str) -> list[Proposal]:
    return list((await db.execute(select(Proposal).where(Proposal.home == home).order_by(Proposal.created_at.desc(), Proposal.key))).scalars())


async def _get(db: AsyncSession, who: Principal, proposal_id: uuid.UUID, version: int) -> Proposal:
    row = (await db.execute(
        select(Proposal).where(Proposal.id == proposal_id, Proposal.home == who.home).with_for_update()
    )).scalar_one_or_none()
    if row is None:
        raise ApiError("not_found", "Sugestão não encontrada.", 404)
    if row.version != version:
        raise ApiError("stale_version", "Esta sugestão mudou. Confira a versão nova.", 409)
    return row


async def _check(db: AsyncSession, row: Proposal) -> None:
    if not allowed(row.rule, await lights(db, row.home)):
        raise ApiError("blocked", "Esta sugestão cita algo fora do cadastro ou da política. Atualize as sugestões.", 409)


async def decide(db: AsyncSession, who: Principal, proposal_id: uuid.UUID, version: int, approve: bool) -> Proposal:
    """Repetir a mesma decisão devolve o mesmo resultado. Nada é enviado ao Home Assistant."""
    row = await _get(db, who, proposal_id, version)
    wanted, state = "approved" if approve else "rejected", shown_state(row)
    if state == wanted:
        return row
    if state == "expired":
        raise ApiError("expired", "O prazo desta sugestão terminou.", 409)
    if state != "pending":
        raise ApiError("already_decided", "Esta sugestão já foi decidida.", 409)
    if approve:
        await _check(db, row)
    row.state, row.decided_at, row.decided_by = wanted, now(), who.id
    await db.commit()
    return row


async def simulate(db: AsyncSession, who: Principal, proposal_id: uuid.UUID, version: int) -> dict:
    """O que aconteceria com os estados de agora. Só lê."""
    row = await _get(db, who, proposal_id, version)
    await _check(db, row)
    rule = row.rule
    await db.commit()  # solta a trava antes de esperar pela rede
    found = await ha_reader.states([d["entity_id"] for d in rule["devices"]])
    wanted = {e: a["service"].rsplit("_", 1)[1] for a in rule["actions"] for e in a["entities"]}
    effects = []
    for d in rule["devices"]:
        state = (found or {}).get(d["entity_id"])
        effects.append(dict(
            entity_id=d["entity_id"], name=d["name"], area=d["area"], current=state, after=wanted[d["entity_id"]],
            changes=None if state not in ("on", "off") else state != wanted[d["entity_id"]],
        ))
    return dict(effects=effects, source="home_assistant" if found is not None else "unavailable",
                would_run=any(e["changes"] for e in effects) if found is not None else None, executed=False)


async def export(db: AsyncSession, who: Principal, proposal_id: uuid.UUID, version: int) -> str:
    """Automação do Home Assistant em YAML, desligada, para a pessoa revisar e colar."""
    row = await _get(db, who, proposal_id, version)
    if row.state != "approved":
        raise ApiError("not_approved", "Aprove a sugestão antes de exportar.", 409)
    await _check(db, row)
    r, q = row.rule, lambda v: json.dumps(v, ensure_ascii=False)
    lines = [
        "# Gerado pelo DomusMind. Revise antes de usar. Nasce desligada; ative no Home Assistant quando quiser.",
        f"- id: {q('domusmind_' + row.key.replace('-', '_'))}", f"  alias: {q(r['title'])}", f"  description: {q(row.reason)}",
        "  initial_state: false", "  triggers:", "    - trigger: sun", f"      event: {r['trigger']['type']}",
        "  conditions:", "    - condition: or", "      conditions:",
    ]
    for c in r["conditions"]:
        lines += ["        - condition: state", f"          entity_id: {q(c['entity_id'])}", f"          state: {q(c['state'])}"]
    lines.append("  actions:")
    for a in r["actions"]:
        lines += [f"    - action: {a['service']}", "      target:", f"        entity_id: {q(a['entities'])}"]
    return "\n".join([*lines, "  mode: single", ""])
