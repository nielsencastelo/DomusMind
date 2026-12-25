"""Rotas da memória que cada pessoa controla. Sempre exigem uma pessoa; terminais não entram."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import ErrorOut
from app.core.auth import Principal, user_caller
from app.core.database import get_db
from app.core.errors import ApiError
from app.models.db_models import Fact
from app.models.schemas import OkResponse
from app.services import facts

router = APIRouter(prefix="/facts", tags=["facts"], responses={c: {"model": ErrorOut} for c in (401, 403, 404, 409, 422, 503)})
Db = Annotated[AsyncSession, Depends(get_db)]


class FactIn(BaseModel):
    content: str = Field(min_length=1, max_length=500)
    scope: Literal["personal", "shared"] = "personal"
    confirm_shared: bool = Field(default=False, description="Obrigatório para passar a compartilhar")
    valid_until: AwareDatetime | None = Field(default=None, description="Depois disso continua na lista, mas não é usada")
    expires_at: AwareDatetime | None = Field(default=None, description="Depois disso é apagada")


class FactChange(FactIn):
    version: int


class FactOut(BaseModel):
    id: uuid.UUID
    content: str
    scope: Literal["personal", "shared"]
    mine: bool
    editable: bool
    origin: Literal["chat", "panel"]
    evidence: str | None = Field(description="Frase dita na conversa; só para quem a disse")
    version: int
    valid_from: datetime
    valid_until: datetime | None
    expires_at: datetime | None
    updated_at: datetime
    in_use: bool = Field(description="Dentro da validade")


def out(f: Fact, who: Principal) -> FactOut:
    mine, at = f.owner_id == who.id, facts.now()
    return FactOut(
        id=f.id, content=f.content, scope=f.scope, mine=mine, editable=mine or who.role == "admin", origin=f.origin,
        evidence=f.evidence if mine else None, version=f.version, valid_from=f.valid_from, valid_until=f.valid_until,
        expires_at=f.expires_at, updated_at=f.updated_at, in_use=f.valid_until is None or f.valid_until > at,
    )


@router.get("", response_model=list[FactOut])
async def list_facts(
    db: Db, q: Annotated[str | None, Query(max_length=200)] = None, who: Principal = Depends(user_caller),
):
    rows = await (facts.search(db, who, q) if q else facts.list_facts(db, who))
    return [out(f, who) for f in rows]


@router.post("", response_model=FactOut, status_code=201)
async def add_fact(payload: FactIn, db: Db, who: Principal = Depends(user_caller)):
    if payload.scope == "shared" and not payload.confirm_shared:
        raise ApiError("share_not_confirmed", "Confirme que as outras pessoas da casa poderão ler.", 422)
    return out(await facts.add(
        db, who, payload.content, origin="panel", scope=payload.scope, valid_until=payload.valid_until, expires_at=payload.expires_at,
    ), who)


@router.put("/{fact_id}", response_model=FactOut)
async def change_fact(fact_id: uuid.UUID, payload: FactChange, db: Db, who: Principal = Depends(user_caller)):
    if payload.scope == "shared" and not payload.confirm_shared:
        known = next((f for f in await facts.list_facts(db, who) if f.id == fact_id), None)
        if known and known.scope != "shared":
            raise ApiError("share_not_confirmed", "Confirme que as outras pessoas da casa poderão ler.", 422)
    return out(await facts.change(
        db, who, fact_id, payload.version, payload.content, scope=payload.scope, origin="panel",
        valid_until=payload.valid_until, expires_at=payload.expires_at,
    ), who)


@router.delete("/{fact_id}", response_model=OkResponse)
async def erase_fact(fact_id: uuid.UUID, db: Db, who: Principal = Depends(user_caller)):
    await facts.erase(db, who, fact_id)
    return OkResponse(ok=True, message="Memória apagada.")


@router.delete("", response_model=OkResponse)
async def erase_all(db: Db, who: Principal = Depends(user_caller)):
    """Apaga as memórias de quem pede, inclusive as que compartilhou."""
    return OkResponse(ok=True, message=f"{await facts.erase_mine(db, who)} memória(s) apagada(s).")
