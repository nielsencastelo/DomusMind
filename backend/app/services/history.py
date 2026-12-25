"""Histórico de eventos: coleta, retenção e a única consulta usada pela API e pela conversa."""

import base64
import hashlib
import json
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import Principal
from app.core.errors import ApiError
from app.core.settings import settings
from app.models.db_models import Camera, EventCoverage, EventRow, EventSourceState, HistorySetting, Room
from app.services import history_query as text
from app.services.event_sources import Batch, EventSource, SourceError, configured, now

OVERLAP = timedelta(minutes=10)  # o Frigate grava o evento um pouco depois de ele começar
OPEN_LIMIT = timedelta(hours=24)  # evento sem fim é relido até este limite
GAP = timedelta(minutes=2)  # intervalo entre leituras que ainda conta como registro contínuo
EVIDENCE = 20


# ── Ajustes ───────────────────────────────────────────────────────────────────

async def get_settings(db: AsyncSession, home: str, lock: bool = False) -> HistorySetting | None:
    q = select(HistorySetting).where(HistorySetting.home == home)
    return (await db.execute(q.with_for_update() if lock else q)).scalar_one_or_none()


async def change_settings(db: AsyncSession, home: str, enabled: bool, retention_days: int) -> None:
    if enabled and home != settings.events_home:
        raise ApiError("no_source", "Esta casa não tem fonte de eventos.", 409)
    if enabled:
        try:
            source = configured()
        except SourceError as exc:
            raise ApiError("no_source", str(exc), 409) from exc
        if not source:
            raise ApiError("no_source", "Configure FRIGATE_URL no servidor antes de ligar.", 409)
    row = await get_settings(db, home, lock=True)
    if row is None:
        row = HistorySetting(home=home, enabled=False, since=now())
        db.add(row)
    if enabled and not row.enabled:
        row.since = now()  # o tempo em que ficou desligado não é recuperado
    row.enabled, row.retention_days = enabled, retention_days
    await db.commit()
    await purge(db)


async def erase(db: AsyncSession, home: str) -> None:
    """Apaga e impede que a próxima leitura traga de volta o que ainda está no Frigate."""
    row = await get_settings(db, home, lock=True)
    if row:
        row.since = now()
    for table in (EventRow, EventCoverage, EventSourceState):
        await db.execute(delete(table).where(table.home == home))
    await db.commit()


async def purge(db: AsyncSession) -> None:
    """Retenção. Vale também com o histórico desligado."""
    for row in (await db.execute(select(HistorySetting))).scalars().all():
        limit = now() - timedelta(days=row.retention_days)
        await db.execute(delete(EventRow).where(EventRow.home == row.home, EventRow.occurred_at < limit))
        await db.execute(delete(EventCoverage).where(EventCoverage.home == row.home, EventCoverage.end < limit))
    await db.commit()


# ── Coleta ────────────────────────────────────────────────────────────────────

async def camera_areas(db: AsyncSession) -> tuple[dict[str, tuple[str, str]], set[str]]:
    """Câmera -> (área, nome mostrado), pelo cadastro de cômodos. Nome repetido em dois cômodos é ignorado."""
    found, repeated = {}, set()
    for camera, room, shown in await db.execute(select(Camera.name, Room.name, Room.friendly_name).join(Room)):
        if camera in found and found[camera][0] != room:
            repeated.add(camera)
        found[camera] = (room, shown or room)
    return {c: a for c, a in found.items() if c not in repeated}, repeated


async def sync(sessions, source: EventSource | None = None) -> str:
    """Uma leitura da fonte. Devolve disabled, no_source, offline, partial ou ok."""
    home = settings.events_home
    async with sessions() as db:
        conf = await get_settings(db, home)
        if not conf or not conf.enabled:
            return "disabled"
        since = conf.since
    try:
        source = source or configured()
        if not source:
            return "no_source"
        async with sessions() as db:
            state = await db.get(EventSourceState, (home, source.name))
            oldest_open = (await db.execute(select(func.min(EventRow.occurred_at)).where(
                EventRow.home == home, EventRow.source == source.name, EventRow.ended_at.is_(None),
                EventRow.occurred_at > now() - OPEN_LIMIT))).scalar()
        after = max(since, state.synced_to - OVERLAP) if state and state.synced_to else since
        if oldest_open:
            after = max(since, min(after, oldest_open))
        at = now()
        batch = await source.fetch(after - timedelta(seconds=1), at)
    except SourceError as exc:
        async with sessions() as db:
            conf = await get_settings(db, home, lock=True)
            if conf and conf.enabled:
                await _state(db, home, source.name if source else "frigate", failed=True, message=str(exc))
            await db.commit()
        return "offline"
    async with sessions() as db:
        conf = await get_settings(db, home, lock=True)  # também impede duas gravações ao mesmo tempo
        if not conf or not conf.enabled:
            return "disabled"
        unknown = await _save(db, home, source, batch, conf.since, at)
        await _state(
            db, home, source.name, failed=False, last_ok_at=at, synced_to=batch.read_to or at,
            message=f"{unknown} câmera(s) sem cômodo com o mesmo nome no cadastro." if unknown else "",
        )
        await db.commit()
    return "partial" if batch.read_to else "ok"


async def _state(db: AsyncSession, home: str, source: str, **values) -> None:
    row = await db.get(EventSourceState, (home, source))
    if row is None:
        row = EventSourceState(home=home, source=source)
        db.add(row)
    for k, v in values.items():
        setattr(row, k, v)


async def _save(db: AsyncSession, home: str, source: EventSource, batch: Batch, since: datetime, at: datetime) -> int:
    areas, repeated = await camera_areas(db)
    unknown, rows = {c for c in repeated if c in batch.live}, []
    for e in batch.events:
        if e.camera not in areas:
            unknown.add(e.camera)
            continue
        if e.start < since or e.start > at + timedelta(minutes=5):
            continue
        area, shown = areas[e.camera]
        label = text.shown_label(e.label, "pt")
        rows.append(dict(
            id=uuid.uuid4(), home=e.home or home, source=source.name, source_event_id=e.id, area=area, camera=e.camera,
            label=e.label, summary=f"Detecção classificada como {label}. Área: {shown}.", occurred_at=e.start,
            ended_at=e.end, simulated=source.simulated,
        ))
    for i in range(0, len(rows), 500):
        q = insert(EventRow).values(rows[i:i + 500])
        await db.execute(q.on_conflict_do_update(
            constraint="uq_events_source",
            set_={c: q.excluded[c] for c in ("area", "camera", "label", "summary", "occurred_at", "ended_at")},
        ))
    spans = [(c, max(start, since), end) for c, start, end in batch.coverage if c in areas and end > since]
    if not batch.read_to:
        spans += [(c, at, at) for c in batch.live if c in areas]
    for camera, start, end in spans:
        last = (await db.execute(select(EventCoverage).where(
            EventCoverage.home == home, EventCoverage.source == source.name, EventCoverage.camera == camera,
            EventCoverage.area == areas[camera][0], EventCoverage.end >= start - GAP, EventCoverage.start <= start,
        ).order_by(EventCoverage.end.desc()).limit(1))).scalar_one_or_none()
        if last:
            last.end = max(last.end, end)
        else:
            db.add(EventCoverage(home=home, source=source.name, camera=camera, area=areas[camera][0], start=start, end=end))
            await db.flush()
    return len({c for c in unknown | (batch.live - set(areas))})


# ── Consulta ──────────────────────────────────────────────────────────────────

async def visible_areas(db: AsyncSession, who: Principal) -> dict[str, str]:
    """Nome interno -> nome mostrado, só da casa e do que o acesso permite."""
    if who.home == settings.events_home:
        found = {n: s or n for n, s in await db.execute(select(Room.name, Room.friendly_name))}
    else:
        found = {}
    for name in (await db.execute(select(EventRow.area).where(EventRow.home == who.home).distinct())).scalars():
        found.setdefault(name, name)
    return found if who.areas is None else {n: s for n, s in found.items() if n in who.areas}


async def require_on(db: AsyncSession, who: Principal) -> HistorySetting:
    conf = await get_settings(db, who.home)
    if not conf or not conf.enabled:
        raise ApiError("history_disabled", "O histórico está desligado.", 409)
    return conf


async def _coverage(db: AsyncSession, home: str, areas: set[str], start: datetime, end: datetime) -> str:
    """complete só se toda câmera das áreas registrou o período inteiro."""
    end = min(end, now())
    if home == settings.events_home:
        wanted = {(c, a) for c, (a, _) in (await camera_areas(db))[0].items() if a in areas}
    else:
        wanted = set()
    rows = (await db.execute(select(EventCoverage).where(
        EventCoverage.home == home, EventCoverage.area.in_(areas), EventCoverage.end >= start, EventCoverage.start < end,
    ).order_by(EventCoverage.start))).scalars().all()
    if not rows:
        return "unknown"
    if not wanted:
        return "partial"
    for key in wanted:
        at = start
        for r in rows:
            if (r.camera, r.area) == key and r.start <= at + GAP:
                at = max(at, r.end)
        if at < end - GAP:
            return "partial"
    # Área pedida sem nenhuma câmera não tem como ser afirmada.
    return "complete" if areas <= {a for _, a in wanted} else "partial"


def _filters(who: Principal, areas: set[str], start: datetime, end: datetime, conf: HistorySetting, labels=()):
    start = max(start, now() - timedelta(days=conf.retention_days))
    rules = [EventRow.home == who.home, EventRow.area.in_(areas), EventRow.occurred_at >= start, EventRow.occurred_at < end]
    return rules + ([EventRow.label.in_(labels)] if labels else [])


async def _check_source(db: AsyncSession, home: str, coverage: str, events) -> str:
    """Havendo eventos, algum registro existiu: a cobertura é no mínimo parcial."""
    if events and coverage == "unknown":
        return "partial"
    if coverage == "unknown":
        states = (await db.execute(select(EventSourceState).where(EventSourceState.home == home))).scalars().all()
        if any(s.failed for s in states):
            raise ApiError("source_unavailable", "A fonte de eventos está fora do ar e não há dados desse período.", 503)
    return coverage


async def page(db: AsyncSession, who: Principal, start: datetime, end: datetime, area: str | None, limit: int, cursor: str | None):
    conf = await require_on(db, who)
    areas = set(await visible_areas(db, who))
    if area is not None:
        areas &= {area}
    mark = hashlib.sha256(json.dumps([str(who.id), start.timestamp(), end.timestamp(), area]).encode()).hexdigest()[:16]
    rules = _filters(who, areas, start, end, conf)
    if cursor:
        try:
            sign, when, last = json.loads(base64.urlsafe_b64decode(cursor.encode()))
            when, last = datetime.fromisoformat(when), uuid.UUID(last)
            if sign != mark or when.tzinfo is None:
                raise ValueError
        except (ValueError, TypeError) as exc:
            raise ApiError("bad_cursor", "Página inválida. Recarregue a lista.", 422) from exc
        rules.append(or_(EventRow.occurred_at < when, and_(EventRow.occurred_at == when, EventRow.id < last)))
    rows = (await db.execute(
        select(EventRow).where(*rules).order_by(EventRow.occurred_at.desc(), EventRow.id.desc()).limit(limit + 1)
    )).scalars().all()
    coverage = await _coverage(db, who.home, areas, start, end)
    if not cursor:
        coverage = await _check_source(db, who.home, coverage, rows)
    elif coverage == "unknown":
        coverage = "partial"
    following = None
    if len(rows) > limit:
        rows = rows[:limit]
        raw = json.dumps([mark, rows[-1].occurred_at.astimezone(timezone.utc).isoformat(), str(rows[-1].id)])
        following = base64.urlsafe_b64encode(raw.encode()).decode()
    return rows, coverage, following


async def ask(db: AsyncSession, who: Principal, question: str, tz: ZoneInfo, lang: str = "pt", chat: bool = False):
    """Resposta por regras. Na conversa, devolve None se a frase não é claramente sobre a casa."""
    conf = await require_on(db, who)
    areas, at = await visible_areas(db, who), now()
    asked = text.understand(question, at, tz, areas)
    if chat and ((asked.needs == "area" and not set(asked.options) < set(areas)) or not (asked.area or asked.timed or asked.needs)):
        return None
    events, counts, coverage = [], Counter(), "unknown"
    if not asked.needs:
        chosen = {asked.area} if asked.area else set(areas)
        rules = _filters(who, chosen, asked.start, asked.end, conf, asked.labels)
        events = (await db.execute(
            select(EventRow).where(*rules).order_by(EventRow.occurred_at.desc(), EventRow.id.desc()).limit(EVIDENCE)
        )).scalars().all()
        counts = Counter({label: n for label, n in await db.execute(
            select(EventRow.label, func.count()).where(*rules).group_by(EventRow.label))})
        coverage = await _coverage(db, who.home, chosen, asked.start, asked.end)
        coverage = await _check_source(db, who.home, coverage, events)
    answer = text.reply(asked, events, counts, coverage, areas, at, tz, lang)
    return dict(
        answer=answer, evidence=events, area=asked.area, coverage=coverage, needs=asked.needs, options=asked.options,
        interval={"from": asked.start, "to": asked.end} if asked.start else None,
    )


async def status(db: AsyncSession, home: str) -> list[dict]:
    conf = await get_settings(db, home)
    if not conf or not conf.enabled:
        return [dict(name="history", state="disabled", message="Histórico desligado.")]
    rows = (await db.execute(select(EventSourceState).where(EventSourceState.home == home))).scalars().all()
    if not rows:
        return [dict(name="history", state="stale", message="Aguardando a primeira leitura. Confira se o celery_worker está ativo.")]
    result = []
    for r in rows:
        late = not r.last_ok_at or now() - r.last_ok_at > timedelta(minutes=3)
        state = "offline" if r.failed else "stale" if late else "ok"
        message = r.message or ("Sem leitura recente. Confira se o celery_worker está ativo." if state == "stale" else "Funcionando.")
        result.append(dict(name=r.source, state=state, last_sync_at=r.last_ok_at, message=message))
    return result
