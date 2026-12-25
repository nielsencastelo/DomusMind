"""Avisos no painel, por pessoa. Terminais não recebem."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import ErrorOut
from app.core.auth import Principal, user_caller
from app.core.database import get_db
from app.core.errors import ApiError
from app.models.db_models import Alert
from app.models.schemas import OkResponse
from app.services import alerts

router = APIRouter(prefix="/alerts", tags=["alerts"], responses={c: {"model": ErrorOut} for c in (401, 403, 404, 422, 503)})
Db = Annotated[AsyncSession, Depends(get_db)]
Person = Annotated[Principal, Depends(user_caller)]
_TIME = r"^([01]\d|2[0-3]):[0-5]\d$"


class AlertSettings(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    enabled: bool
    light_hours: int = Field(ge=1, le=48, description="Avisar se uma luz ficar ligada por tantas horas")
    person_seen: bool = Field(description="Avisar quando o histórico registrar uma pessoa")
    quiet_start: str = Field(pattern=_TIME, description="Início do silêncio, no fuso da casa; igual ao fim é sem silêncio")
    quiet_end: str = Field(pattern=_TIME)
    max_per_day: int = Field(ge=1, le=50)


class AlertSettingsIn(AlertSettings):
    consent: bool = Field(default=False, description="Obrigatório para ligar")


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: Literal["light_on", "person_seen"]
    message: str = Field(description="Texto simples; nunca HTML")
    created_at: datetime
    seen_at: datetime | None


class PreviewItem(BaseModel):
    kind: Literal["light_on", "person_seen"]
    message: str
    held: Literal["quiet", "limit", "repeated"] | None = Field(description="Por que não avisaria agora")
    sample: bool = Field(default=False, description="Exemplo, sem nada real por trás")


class Preview(BaseModel):
    items: list[PreviewItem]
    sent: Literal[False] = False


@router.get("/settings", response_model=AlertSettings)
async def get_settings(db: Db, who: Person):
    return await alerts.get_settings(db, who)


@router.put("/settings", response_model=AlertSettings)
async def set_settings(payload: AlertSettingsIn, db: Db, who: Person):
    if payload.enabled and not payload.consent and not (await alerts.get_settings(db, who)).enabled:
        raise ApiError("consent_required", "Confirme que aceita a observação antes de ligar os avisos.", 422)
    return await alerts.change_settings(db, who, **payload.model_dump(exclude={"consent"}))


@router.post("/preview", response_model=Preview)
async def preview(db: Db, who: Person):
    """O que seria avisado agora. Não grava nem envia."""
    conf = await alerts.get_settings(db, who)
    items = await alerts.decide(db, conf, alerts.now()) if conf.enabled else []
    if not items:
        held = "quiet" if alerts.quiet(conf, alerts.now()) else None
        items = [dict(kind="light_on", message=f"Exemplo: Luz da varanda está ligada há {conf.light_hours} horas.", held=held, sample=True)]
    return Preview(items=items)


class SummaryIn(BaseModel):
    language: Literal["pt", "en", "es"] = "pt"


class Summary(BaseModel):
    text: str = Field(description="Texto simples; nunca HTML")
    source: Literal["rules", "local_ai"] = Field(description="local_ai pode errar: mostre os avisos junto")
    count: int


@router.post("/summary", response_model=Summary)
async def summary(payload: SummaryIn, db: Db, who: Person):
    """Resume os avisos não lidos. Só usa modelo deste computador ou da rede local."""
    return await alerts.summary(db, who, payload.language)


@router.get("", response_model=list[AlertOut])
async def list_alerts(db: Db, who: Person):
    return (await db.execute(select(Alert).where(Alert.user_id == who.id).order_by(Alert.created_at.desc()).limit(100))).scalars().all()


@router.post("/{alert_id}/seen", response_model=OkResponse)
async def seen(alert_id: uuid.UUID, db: Db, who: Person):
    row = await db.get(Alert, alert_id)
    if row is None or row.user_id != who.id:
        raise ApiError("not_found", "Aviso não encontrado.", 404)
    row.seen_at = row.seen_at or alerts.now()
    await db.commit()
    return OkResponse(ok=True, message="Aviso lido.")


@router.delete("", response_model=OkResponse)
async def erase(db: Db, who: Person):
    await db.execute(delete(Alert).where(Alert.user_id == who.id))
    await db.commit()
    return OkResponse(ok=True, message="Avisos apagados.")
