"""Quem chama e o que pode. Contas entram com senha; terminais, com token próprio e escopo mínimo.

Com AUTH_REQUIRED=false as rotas antigas ficam como sempre foram. /auth e /events exigem identidade nos dois casos.
"""

import asyncio
import base64
import hashlib
import hmac
import re
import secrets
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from fastapi import WebSocketException
from sqlalchemy import or_, select
from starlette.requests import HTTPConnection

from app.core import database
from app.core.errors import ApiError
from app.core.settings import settings
from app.models.db_models import AuthToken, User

COOKIE = "domus_session"
_N, _R, _P = 2**15, 8, 1
_slots = asyncio.Semaphore(2)  # cada cálculo usa 32 MB


# ── Senha e token ─────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, maxmem=2**26)
    return f"scrypt${base64.b64encode(salt).decode()}${base64.b64encode(key).decode()}"


def _check(password: str, stored: str) -> bool:
    _, salt, key = stored.split("$")
    found = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), n=_N, r=_R, p=_P, maxmem=2**26)
    return hmac.compare_digest(found, base64.b64decode(key))


_NOBODY = "scrypt$" + base64.b64encode(b"0" * 16).decode() + "$" + base64.b64encode(b"0" * 64).decode()


async def verify_password(password: str, stored: str | None) -> bool:
    """Conta inexistente gasta o mesmo tempo, para não revelar quais nomes existem."""
    async with _slots:
        return await asyncio.to_thread(_check, password, stored or _NOBODY)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def issue(db, *, kind: str, home: str, name: str, user_id=None, areas=None, days: int | None = None):
    """Cria sessão ou terminal. O token só existe aqui: o banco guarda o hash."""
    token = ("dmt_" if kind == "terminal" else "dms_") + secrets.token_urlsafe(32)
    row = AuthToken(
        token_hash=digest(token), kind=kind, home=home, name=name, user_id=user_id, areas=areas,
        expires_at=datetime.now(timezone.utc) + timedelta(days=days) if days else None,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return token, row


# ── Identidade ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Principal:
    id: uuid.UUID
    name: str
    home: str
    role: str  # admin | member | terminal
    token_id: uuid.UUID
    areas: tuple[str, ...] | None = field(default=None)  # None: todas as áreas da casa


def allowed_origin(conn: HTTPConnection) -> bool:
    """Cookie só vale vindo das nossas páginas. Sem Origin é navegação, <img> ou programa; SameSite cobre o resto."""
    origin = conn.headers.get("origin")
    if origin is None:
        return True
    return origin in settings.origins or urlsplit(origin).netloc == conn.headers.get("host")


async def identify(conn: HTTPConnection) -> Principal | None:
    header = conn.headers.get("authorization", "")
    if header:
        token = header[7:] if header.lower().startswith("bearer ") else ""
    else:
        token = conn.cookies.get(COOKIE, "")
        if token and not allowed_origin(conn):
            raise ApiError("bad_origin", "Origem não autorizada.", 403)
    if not token:
        return None
    try:
        async with database.AsyncSessionLocal() as db:
            found = (await db.execute(
                select(AuthToken, User).outerjoin(User, AuthToken.user_id == User.id).where(
                    AuthToken.token_hash == digest(token),
                    AuthToken.revoked_at.is_(None),
                    or_(AuthToken.expires_at.is_(None), AuthToken.expires_at > datetime.now(timezone.utc)),
                )
            )).first()
    except Exception as exc:
        raise ApiError("auth_unavailable", "Não foi possível verificar o acesso. Tente de novo.", 503) from exc
    if not found:
        return None
    row, user = found
    if row.kind == "terminal":
        return Principal(row.id, row.name, row.home, "terminal", row.id, tuple(row.areas or ()))
    if not user or not user.active:
        return None
    return Principal(user.id, user.name, user.home, user.role, row.id)


# ── Permissões das rotas ──────────────────────────────────────────────────────

RANK = {"terminal": 0, "member": 1, "admin": 2}
_P1 = "/api/v1"
# O que não está aqui exige administrador: rota nova nasce fechada.
RULES = [
    ("terminal", "POST", r"/chat/query"),
    ("member", "POST", r"/chat|/chat/(?:transcribe-file|speech|speech-audio)"),
    ("member", "GET", r"/chat/audio/config|/chat/history/[^/]+"),
    ("member", "WS", r"/chat/ws/[^/]+"),
    ("member", "POST", r"/vision/describe|/devices/light"),
    ("member", "GET", r"/vision/stream/.+|/devices/(?:rooms|cameras)|/devices/ha/.+"),
]


def level(method: str, path: str) -> str:
    for role, verb, rule in RULES:
        if method == verb and re.fullmatch(_P1 + "(?:" + rule + ")", path):
            return role
    return "admin"


def _require(principal: Principal | None, role: str) -> Principal:
    if principal is None:
        raise ApiError("unauthenticated", "Entre para continuar.", 401)
    if RANK[principal.role] < RANK[role]:
        raise ApiError("forbidden", "Seu acesso não permite esta operação.", 403)
    return principal


async def gate(conn: HTTPConnection) -> None:
    """Protege as rotas antigas quando AUTH_REQUIRED=true."""
    conn.state.principal = None
    if not settings.auth_required:
        return
    ws = conn.scope["type"] == "websocket"
    try:
        who = await identify(conn)
        conn.state.principal = _require(who, level("WS" if ws else conn.scope["method"], conn.scope["path"]))
    except ApiError as exc:
        if ws:
            raise WebSocketException(1008, exc.code) from exc
        raise


async def any_caller(conn: HTTPConnection) -> Principal:
    return _require(await identify(conn), "terminal")


async def user_caller(conn: HTTPConnection) -> Principal:
    return _require(await identify(conn), "member")


async def admin_caller(conn: HTTPConnection) -> Principal:
    return _require(await identify(conn), "admin")


def own_session(conn: HTTPConnection, session_id: str) -> str:
    """Chave da conversa no servidor. Com acesso ligado, adivinhar o session_id de outra pessoa não abre nada."""
    who = getattr(conn.state, "principal", None)
    return session_id if who is None else digest(f"{who.id}:{session_id}")


def is_terminal(conn: HTTPConnection) -> bool:
    who = getattr(conn.state, "principal", None)
    return bool(who and who.role == "terminal")


def is_admin(conn: HTTPConnection) -> bool:
    """Sem acesso obrigatório não há papéis: vale o comportamento anterior."""
    who = getattr(conn.state, "principal", None)
    return who is None or who.role == "admin"
