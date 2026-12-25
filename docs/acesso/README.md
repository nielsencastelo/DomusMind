# Acesso à Platform

Contas, sessões e terminais do backend original (`backend/`). O Studio tem token próprio e não usa isto.

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Por que é assim e o que falta |
| [../implementacao/contrato.md](../implementacao/contrato.md) | Rotas e erros |

| Código | Papel |
|---|---|
| `backend/app/core/auth.py` | Senha, token, identidade e tabela `RULES` de permissões |
| `backend/app/api/v1/auth.py` | Rotas `/auth` |
| `backend/app/accounts.py` | Contas pela linha de comando |
| `backend/alembic/versions/004_auth.py` | Tabelas `users` e `auth_tokens` |

**Situação (25/12/2026):** servidor e tela de entrada prontos, **desligado por padrão**. Desligado, as rotas antigas continuam abertas a quem alcança a porta 8000.

## Ligar

Crie a conta antes de ligar: sem conta, ninguém entra. Reconstrua o frontend, pois a versão antiga não tem tela de entrada.

1. `docker compose exec backend python -m app.accounts criar NOME --admin`. Pede a senha, de 10 caracteres ou mais.
2. No `.env` da raiz: `AUTH_REQUIRED=true`. Se abrir por outro endereço, inclua-o em `ALLOWED_ORIGINS`. Com HTTPS, `COOKIE_SECURE=true`.
3. `docker compose up -d --build backend frontend`.
4. Para um aparelho compartilhado, crie um terminal na tela **Acessos**. O token aparece uma única vez.
5. Se o Studio usa este backend, crie um terminal e ponha o token em `DOMUS_TOKEN`, no `studio/.env`. Só o modo "somente consulta" funciona com ele.

Outros comandos: `senha NOME`, `desativar NOME`, `ativar NOME`, `listar`. Os três primeiros encerram as sessões da pessoa.

Voltar atrás: `AUTH_REQUIRED=false`. As contas ficam guardadas. Para remover as tabelas, `alembic downgrade 003`.
