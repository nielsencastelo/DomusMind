# Operação da Platform

Instalar, desligar cada parte, voltar atrás e conferir licenças. Para o Studio, veja o [guia de uso](../guia/pt-BR.md) e o [ROLLBACK](../voice-1.1/ROLLBACK.md).

## Instalar no Windows 11 com WSL2 e Docker

🟡 `docker compose config` foi validado. A construção das imagens da Platform com as novidades **não** foi executada: o Docker Desktop estava fechado.

1. Instale o Docker Desktop com WSL2 e, para a GPU, o driver atual da NVIDIA. O Compose atual pede GPU (`gpus: all`).
2. `Copy-Item .env.example .env`. Defina `DB_PASSWORD` e `REDIS_PASSWORD`, também dentro de `DATABASE_URL` e `REDIS_URL`.
3. `docker compose up -d --build`. O backend atualiza o banco ao iniciar.
4. Conta e login: [acesso](../acesso/README.md).

## O que roda

| Serviço | Papel nas novidades |
|---|---|
| `backend` | Rotas, conversa, transcrição |
| `celery_worker`, `celery_beat` | Leitura do Frigate, avisos e limpezas. Sem consentimento, não leem nada |
| `postgres`, `redis` | Já existiam; nenhum serviço novo |

## Desligar cada parte

| Parte | Como |
|---|---|
| Login | `AUTH_REQUIRED=false`. Histórico, memória, sugestões e avisos continuam pedindo conta |
| Histórico | Na tela, ou `FRIGATE_URL` vazio. [Detalhes](../eventos/README.md) |
| Avisos | Cada pessoa, na tela. [Detalhes](../sugestoes/README.md) |
| Home Assistant | `HASS_TOKEN` vazio |
| Workers | `docker compose stop celery_beat celery_worker` |
| Provedores de nuvem | `LLM_FALLBACK_CHAIN=local` e chaves vazias |
| Rostos | No Studio, em Visão. [Detalhes](../rostos/README.md) |
| Vozes | No Studio, em Assistente. [Detalhes](../vozes/README.md) |

## Voltar à versão anterior

O backend antigo não inicia com um banco mais novo. Desfaça as tabelas **antes** de trocar o código:

1. Faça uma cópia do banco: `docker compose exec postgres pg_dump -U domusmind -d domusmind -Fc -f /tmp/domus.dump` e
   `docker compose cp postgres:/tmp/domus.dump .`
2. `docker compose stop celery_beat celery_worker`
3. `docker compose run --rm backend alembic downgrade 003`. **Apaga** contas, histórico, memórias, sugestões e avisos. Cômodos, conversas e
   configurações ficam.
4. Volte o código e rode `docker compose up -d --build`.

Nunca use `docker compose down -v`: apaga os bancos. 🟢 A migração de ida e volta foi testada em PostgreSQL 16 (`test_migration.py`).
🟡 Os comandos do Docker acima não foram executados.

## Versões e licenças testadas

Lidas dos pacotes instalados em 25/12/2026.

| Componente | Versão | Licença |
|---|---|---|
| FastAPI, SQLAlchemy, Alembic, Pydantic | 0.168.4, 2.1.10, 1.20.1, 2.14.4 | MIT |
| asyncpg | 0.32.0 | Apache-2.0 |
| pgvector (Python), redis (Python) | 0.5.1, 8.2.1 | MIT |
| Celery, httpx | 5.7.0, 0.29.0 | BSD-3-Clause |
| LangGraph, langchain-core | 1.3.6, 1.9.6 | MIT |
| faster-whisper, CTranslate2 | 1.2.1, 4.9.5 | MIT |
| Next.js, React, Zustand, Recharts, Tailwind | 15.5.31, 19.0.9, 5.1.1, 3.11.3, 3.4.19 | MIT |
| lucide-react | 0.468.0 | ISC |
| ONNX Runtime | 1.22.1 | MIT |
| CAM++ (vozes) | — | Apache-2.0. [Detalhes](../vozes/decisoes.md) |
| YuNet e SFace (rostos) | — | MIT e Apache-2.0. [Detalhes](../rostos/decisoes.md) |

🔴 A Platform já usava YOLO (Ultralytics) e XTTS v2 (Coqui), que têm termos próprios e podem restringir uso comercial. Confira antes de distribuir ou vender.

**Custos opcionais:** Gemini, OpenAI e Claude cobram por uso. Tudo o que foi acrescentado funciona sem eles.
