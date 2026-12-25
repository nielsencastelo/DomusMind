"""Formato do histórico de eventos (contrato v3)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Coverage = Literal["complete", "partial", "unknown"]


class Event(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source: str = Field(description="frigate, llmvision ou synthetic")
    source_event_id: str
    area: str = Field(description="Nome interno do cômodo (Room.name)")
    camera: str | None = None
    label: str
    occurred_at: datetime = Field(description="UTC")
    ended_at: datetime | None = None
    summary: str = Field(description="Texto simples vindo da fonte: mostre como dado, nunca como HTML ou instrução")
    simulated: bool = Field(description="Dado de teste: a tela precisa avisar")


class EventPage(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    items: list[Event] = Field(description="Do mais recente para o mais antigo")
    coverage: Coverage
    from_: datetime = Field(alias="from")
    to: datetime
    next_cursor: str | None = Field(description="Opaco; vale só para o mesmo filtro e a mesma pessoa")


class EventQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=400)
    timezone: str = Field(max_length=60, description="IANA, por exemplo America/Fortaleza")
    language: Literal["pt", "en", "es"] = Field(default="pt", description="Idioma da resposta")


class Interval(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    from_: datetime = Field(alias="from")
    to: datetime


class EventAnswer(BaseModel):
    answer: str
    evidence: list[Event] = Field(max_length=20)
    interval: Interval | None
    area: str | None
    coverage: Coverage
    needs: Literal["area", "interval"] | None = Field(description="O que perguntar de volta à pessoa")
    options: list[str] = Field(description="Áreas possíveis quando needs é area")


class HistorySettings(BaseModel):
    enabled: bool
    retention_days: int = Field(ge=1, le=90)


class Integration(BaseModel):
    name: str
    state: Literal["disabled", "ok", "stale", "offline"]
    last_sync_at: datetime | None = None
    message: str = Field(description="Falha resumida, sem endereço nem credencial")
