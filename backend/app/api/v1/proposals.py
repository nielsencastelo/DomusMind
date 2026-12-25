"""Sugestões de automação: ver, simular, decidir e exportar. Nenhuma rota aciona aparelho."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import ErrorOut
from app.core.auth import Principal, admin_caller
from app.core.database import get_db
from app.models.db_models import Proposal
from app.services import proposals

router = APIRouter(prefix="/proposals", tags=["proposals"], responses={c: {"model": ErrorOut} for c in (401, 403, 404, 409, 422, 503)})
Db = Annotated[AsyncSession, Depends(get_db)]
Admin = Annotated[Principal, Depends(admin_caller)]


class RuleTrigger(BaseModel):
    type: Literal["sunrise", "sunset"]


class RuleCondition(BaseModel):
    entity_id: str
    state: str


class RuleAction(BaseModel):
    service: str
    entities: list[str]


class RuleDevice(BaseModel):
    entity_id: str
    name: str
    area: str


class Rule(BaseModel):
    title: str
    trigger: RuleTrigger
    conditions: list[RuleCondition] = Field(description="Basta uma ser verdadeira")
    actions: list[RuleAction]
    devices: list[RuleDevice]


class ProposalOut(BaseModel):
    id: uuid.UUID
    version: int
    state: Literal["pending", "approved", "rejected", "expired"]
    rule: Rule
    reason: str
    valid_until: datetime
    created_at: datetime
    decided_at: datetime | None
    executed: Literal[False] = Field(default=False, description="Aprovar não executa: a escrita não existe nesta versão")


class DecisionIn(BaseModel):
    version: int
    decision: Literal["approve", "reject"]


class VersionIn(BaseModel):
    version: int


class Effect(BaseModel):
    entity_id: str
    name: str
    area: str
    current: str | None = Field(description="Estado lido agora; null se não foi possível ler")
    after: str
    changes: bool | None


class Simulation(BaseModel):
    effects: list[Effect]
    source: Literal["home_assistant", "unavailable"]
    would_run: bool | None
    executed: Literal[False] = False


class Export(BaseModel):
    filename: str
    content: str
    executed: Literal[False] = False


def out(p: Proposal) -> ProposalOut:
    return ProposalOut(
        id=p.id, version=p.version, state=proposals.shown_state(p), rule=p.rule, reason=p.reason, valid_until=p.valid_until,
        created_at=p.created_at, decided_at=p.decided_at,
    )


@router.get("", response_model=list[ProposalOut])
async def list_proposals(db: Db, who: Admin):
    return [out(p) for p in await proposals.list_all(db, who.home)]


@router.post("/suggest", response_model=list[ProposalOut])
async def suggest(db: Db, who: Admin):
    """Procura sugestões no cadastro de aparelhos."""
    await proposals.suggest(db, who.home)
    return [out(p) for p in await proposals.list_all(db, who.home)]


@router.post("/{proposal_id}/decision", response_model=ProposalOut)
async def decide(proposal_id: uuid.UUID, payload: DecisionIn, db: Db, who: Admin):
    return out(await proposals.decide(db, who, proposal_id, payload.version, payload.decision == "approve"))


@router.post("/{proposal_id}/simulate", response_model=Simulation)
async def simulate(proposal_id: uuid.UUID, payload: VersionIn, db: Db, who: Admin):
    return await proposals.simulate(db, who, proposal_id, payload.version)


@router.get("/{proposal_id}/export", response_model=Export)
async def export(proposal_id: uuid.UUID, version: Annotated[int, Query()], db: Db, who: Admin):
    return Export(filename="domusmind-automacao.yaml", content=await proposals.export(db, who, proposal_id, version))
