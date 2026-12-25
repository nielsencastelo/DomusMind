"""Rotas do histórico. Até a CC2 o recurso está desligado e não pode ser ligado; acesso e validação já são os definitivos."""

from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime

from app.api.v1.auth import ErrorOut
from app.core.auth import Principal, admin_caller, any_caller
from app.core.errors import ApiError
from app.models.events import EventAnswer, EventPage, EventQuestion, HistorySettings, Integration
from app.models.schemas import OkResponse

router = APIRouter(tags=["events"], responses={c: {"model": ErrorOut} for c in (401, 403, 409, 422, 501, 503)})

OFF = HistorySettings(enabled=False, retention_days=7)


def _off():
    return ApiError("history_disabled", "O histórico está desligado.", 409)


def _area(who: Principal, area: str | None) -> None:
    """Área proibida e área inexistente recebem a mesma resposta."""
    if area is not None and who.areas is not None and area not in who.areas:
        raise ApiError("forbidden_area", "Área não disponível para este acesso.", 403)


@router.get("/events", response_model=EventPage)
async def list_events(
    from_: Annotated[AwareDatetime, Query(alias="from", description="Com fuso; incluído")],
    to: Annotated[AwareDatetime, Query(description="Com fuso; excluído")],
    area: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[str | None, Query(max_length=300)] = None,
    who: Principal = Depends(any_caller),
):
    if from_ >= to or (to - from_).days > 90:
        raise ApiError("bad_range", "Informe um intervalo válido, de até 90 dias.", 422)
    _area(who, area)
    raise _off()


@router.post("/events/query", response_model=EventAnswer)
async def query_events(payload: EventQuestion, who: Principal = Depends(any_caller)):
    try:
        ZoneInfo(payload.timezone)
    except Exception as exc:
        raise ApiError("bad_timezone", "Fuso horário desconhecido.", 422) from exc
    raise _off()


@router.delete("/events", response_model=OkResponse)
async def erase_events(who: Principal = Depends(admin_caller)):
    """Apaga todo o histórico da casa. Funciona com o recurso desligado."""
    return OkResponse(ok=True, message="Histórico apagado.")


@router.get("/events/settings", response_model=HistorySettings)
async def history_settings(who: Principal = Depends(admin_caller)):
    return OFF


@router.put("/events/settings", response_model=HistorySettings)
async def set_history(payload: HistorySettings, who: Principal = Depends(admin_caller)):
    if payload.enabled:
        raise ApiError("not_ready", "O histórico ainda não está disponível nesta versão.", 501)
    return OFF


@router.get("/integrations/status", response_model=list[Integration])
async def integrations(who: Principal = Depends(admin_caller)):
    return [Integration(name="history", state="disabled", message="Histórico desligado.")]
