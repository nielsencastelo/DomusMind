"""Contas da casa, pela linha de comando de quem administra o servidor. Não existe conta nem senha padrão.

docker compose exec backend python -m app.accounts criar NOME --admin
"""

import argparse
import asyncio
import getpass
import re
import sys
from datetime import datetime, timezone

from sqlalchemy import select, update

from app.core import database
from app.core.auth import hash_password
from app.models.db_models import AuthToken, User


async def run(action: str, name: str = "", *, password: str = "", admin: bool = False, home: str = "casa") -> str:
    name = name.strip().lower()
    async with database.AsyncSessionLocal() as db:
        if action == "listar":
            rows = (await db.execute(select(User).order_by(User.name))).scalars()
            return "\n".join(f"{u.name}  {u.role}  {u.home}{'' if u.active else '  desativada'}" for u in rows) or "Nenhuma conta."
        user = (await db.execute(select(User).where(User.name == name))).scalar_one_or_none()
        if action in ("criar", "senha") and len(password) < 10:
            raise ValueError("Use uma senha com pelo menos 10 caracteres.")
        if action == "criar":
            if user:
                raise ValueError("Já existe uma conta com esse nome.")
            if not re.fullmatch(r"[\w.-]{2,60}", name):
                raise ValueError("Use letras, números, ponto, hífen ou sublinhado no nome.")
            db.add(User(name=name, home=home, role="admin" if admin else "member", password_hash=hash_password(password)))
            await db.commit()
            return "Conta criada."
        if not user:
            raise ValueError("Conta não encontrada.")
        if action == "senha":
            user.password_hash = hash_password(password)
        else:
            user.active = action == "ativar"
        # Trocar a senha ou desativar encerra o que estava aberto.
        await db.execute(update(AuthToken).where(AuthToken.user_id == user.id, AuthToken.revoked_at.is_(None))
                         .values(revoked_at=datetime.now(timezone.utc)))
        await db.commit()
        return "Pronto. As sessões abertas foram encerradas."


def main() -> None:
    p = argparse.ArgumentParser(description="Contas do DomusMind")
    p.add_argument("acao", choices=["criar", "senha", "desativar", "ativar", "listar"])
    p.add_argument("nome", nargs="?", default="")
    p.add_argument("--admin", action="store_true")
    a = p.parse_args()
    password = ""
    if a.acao != "listar" and not a.nome:
        p.error("informe o nome da conta")
    if a.acao in ("criar", "senha"):
        password = getpass.getpass("Senha: ")
        if getpass.getpass("Repita: ") != password:
            sys.exit("As senhas não são iguais.")
    try:
        print(asyncio.run(run(a.acao, a.nome, password=password, admin=a.admin)))
    except ValueError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
