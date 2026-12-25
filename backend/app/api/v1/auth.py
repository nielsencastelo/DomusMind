import time
import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (
    COOKIE,
    Principal,
    admin_caller,
    allowed_origin,
    any_caller,
    identify,
    issue,
    user_caller,
    verify_password,
)
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.settings import settings
from app.models.db_models import AuthToken, User
from app.models.schemas import OkResponse


class ErrorOut(BaseModel):
    detail: str
    code: str


router = APIRouter(
    prefix="/auth", tags=["auth"], responses={c: {"model": ErrorOut} for c in (401, 403, 404, 429, 503)}
)

TRIES, WINDOW = 5, 300
_failures: dict[tuple[str, str], list[float]] = {}


class Me(BaseModel):
    id: uuid.UUID
    name: str
    role: Literal["admin", "member", "terminal"]
    home: str
    areas: list[str] | None = Field(description="Áreas permitidas; null são todas")


class AuthStatus(BaseModel):
    required: bool = Field(description="O servidor exige entrada nas rotas da casa")
    user: Me | None


class LoginIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=1, max_length=200)


class SessionOut(BaseModel):
    id: uuid.UUID
    name: str
    created_at: datetime
    expires_at: datetime | None
    current: bool = False


class TerminalIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    areas: list[str] = Field(default_factory=list, max_length=50, description="Nomes de cômodos; vazio é nenhum")


class TerminalOut(BaseModel):
    id: uuid.UUID
    name: str
    areas: list[str]
    created_at: datetime


class TerminalCreated(TerminalOut):
    token: str = Field(description="Mostrado só uma vez")


def me(p: Principal) -> Me:
    return Me(id=p.id, name=p.name, role=p.role, home=p.home, areas=None if p.areas is None else list(p.areas))


@router.get("/status", response_model=AuthStatus)
async def status(request: Request):
    """Público: diz se a interface precisa mostrar a tela de entrada."""
    who = await identify(request)
    return AuthStatus(required=settings.auth_required, user=me(who) if who else None)


@router.post("/login", response_model=Me)
async def login(payload: LoginIn, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    if not allowed_origin(request):
        raise ApiError("bad_origin", "Origem não autorizada.", 403)
    now, name = time.monotonic(), payload.name.strip().lower()
    key = (request.client.host if request.client else "", name)
    for k in [k for k, v in _failures.items() if now - v[-1] > WINDOW]:
        del _failures[k]
    recent = [t for t in _failures.get(key, []) if now - t < WINDOW]
    if len(recent) >= TRIES:
        wait = int(WINDOW - (now - recent[0])) + 1
        raise ApiError("too_many_tries", "Muitas tentativas. Aguarde alguns minutos.", 429, {"Retry-After": str(wait)})
    _failures[key] = recent + [now]  # conta antes de verificar: pedidos simultâneos não furam o limite
    user = (await db.execute(select(User).where(User.name == name))).scalar_one_or_none()
    ok = await verify_password(payload.password, user.password_hash if user else None)
    if not ok or not user or not user.active:
        raise ApiError("bad_credentials", "Nome ou senha incorretos.", 401)
    _failures.pop(key, None)
    agent = request.headers.get("user-agent", "navegador")[:60]
    token, row = await issue(db, kind="session", home=user.home, name=agent, user_id=user.id, days=settings.session_days)
    response.set_cookie(
        COOKIE, token, max_age=settings.session_days * 86400, httponly=True, samesite="strict",
        secure=settings.cookie_secure or request.url.scheme == "https", path="/",
    )
    return me(Principal(user.id, user.name, user.home, user.role, row.id))


async def _revoke(db: AsyncSession, row: AuthToken | None) -> OkResponse:
    if row is None or row.revoked_at is not None:
        raise ApiError("not_found", "Acesso não encontrado.", 404)
    row.revoked_at = datetime.now(timezone.utc)
    await db.commit()
    return OkResponse(ok=True, message="Acesso encerrado.")


@router.post("/logout", response_model=OkResponse)
async def logout(response: Response, who: Principal = Depends(user_caller), db: AsyncSession = Depends(get_db)):
    response.delete_cookie(COOKIE, path="/")
    return await _revoke(db, await db.get(AuthToken, who.token_id))


@router.get("/me", response_model=Me)
async def whoami(who: Principal = Depends(any_caller)):
    return me(who)


@router.get("/sessions", response_model=list[SessionOut])
async def sessions(who: Principal = Depends(user_caller), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(AuthToken).where(
            AuthToken.user_id == who.id, AuthToken.revoked_at.is_(None),
            AuthToken.expires_at > datetime.now(timezone.utc),
        ).order_by(AuthToken.created_at.desc())
    )).scalars()
    return [
        SessionOut(id=r.id, name=r.name, created_at=r.created_at, expires_at=r.expires_at, current=r.id == who.token_id)
        for r in rows
    ]


@router.delete("/sessions/{session_id}", response_model=OkResponse)
async def end_session(session_id: uuid.UUID, who: Principal = Depends(user_caller), db: AsyncSession = Depends(get_db)):
    row = await db.get(AuthToken, session_id)
    return await _revoke(db, row if row and row.user_id == who.id else None)


@router.get("/terminals", response_model=list[TerminalOut])
async def terminals(who: Principal = Depends(admin_caller), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(AuthToken).where(
            AuthToken.kind == "terminal", AuthToken.home == who.home, AuthToken.revoked_at.is_(None)
        ).order_by(AuthToken.created_at)
    )).scalars()
    return [TerminalOut(id=r.id, name=r.name, areas=r.areas or [], created_at=r.created_at) for r in rows]


@router.post("/terminals", response_model=TerminalCreated, status_code=201)
async def add_terminal(payload: TerminalIn, who: Principal = Depends(admin_caller), db: AsyncSession = Depends(get_db)):
    token, r = await issue(db, kind="terminal", home=who.home, name=payload.name, areas=payload.areas)
    return TerminalCreated(id=r.id, name=r.name, areas=r.areas or [], created_at=r.created_at, token=token)


@router.delete("/terminals/{terminal_id}", response_model=OkResponse)
async def end_terminal(terminal_id: uuid.UUID, who: Principal = Depends(admin_caller), db: AsyncSession = Depends(get_db)):
    row = await db.get(AuthToken, terminal_id)
    return await _revoke(db, row if row and row.kind == "terminal" and row.home == who.home else None)
