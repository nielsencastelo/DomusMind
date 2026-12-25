"""Rotas do histórico de eventos. Sempre exigem identidade."""

from datetime import timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import ErrorOut
from app.core.auth import Principal, admin_caller, any_caller
from app.core.database import get_db
from app.core.errors import ApiError
from app.models.events import EventAnswer, EventPage, EventQuestion, HistorySettings, Integration
from app.models.schemas import OkResponse
from app.services import history

router = APIRouter(tags=["events"], responses={c: {"model": ErrorOut} for c in (401, 403, 409, 422, 503)})

Db = Annotated[AsyncSession, Depends(get_db)]


def zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except Exception as exc:
        raise ApiError("bad_timezone", "Fuso horário desconhecido.", 422) from exc


@router.get("/events", response_model=EventPage)
async def list_events(
    db: Db,
    from_: Annotated[AwareDatetime, Query(alias="from", description="Com fuso; incluído")],
    to: Annotated[AwareDatetime, Query(description="Com fuso; excluído")],
    area: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[str | None, Query(max_length=300)] = None,
    who: Principal = Depends(any_caller),
):
    if from_ >= to or to - from_ > timedelta(days=90):
        raise ApiError("bad_range", "Informe um intervalo válido, de até 90 dias.", 422)
    # Área proibida e área inexistente recebem a mesma resposta.
    if area is not None and who.areas is not None and area not in who.areas:
        raise ApiError("forbidden_area", "Área não disponível para este acesso.", 403)
    rows, coverage, following = await history.page(db, who, from_, to, area, limit, cursor)
    return {"items": rows, "coverage": coverage, "from": from_, "to": to, "next_cursor": following}


@router.post("/events/query", response_model=EventAnswer)
async def query_events(payload: EventQuestion, db: Db, who: Principal = Depends(any_caller)):
    return await history.ask(db, who, payload.question, zone(payload.timezone), payload.language)


@router.delete("/events", response_model=OkResponse)
async def erase_events(db: Db, who: Principal = Depends(admin_caller)):
    """Apaga todo o histórico da casa no DomusMind. Funciona com o recurso desligado e não apaga nada no Frigate."""
    await history.erase(db, who.home)
    return OkResponse(ok=True, message="Histórico apagado.")


@router.get("/events/settings", response_model=HistorySettings)
async def history_settings(db: Db, who: Principal = Depends(admin_caller)):
    row = await history.get_settings(db, who.home)
    return HistorySettings(enabled=row.enabled, retention_days=row.retention_days) if row else HistorySettings(enabled=False, retention_days=7)


@router.put("/events/settings", response_model=HistorySettings)
async def set_history(payload: HistorySettings, db: Db, who: Principal = Depends(admin_caller)):
    await history.change_settings(db, who.home, payload.enabled, payload.retention_days)
    return payload


@router.get("/integrations/status", response_model=list[Integration])
async def integrations(db: Db, who: Principal = Depends(admin_caller)):
    return await history.status(db, who.home)
