# Registro · servidor

## 25/12/2026 · Rostos no Studio

- **Branch e base:** `main`, a partir de `46bef81`. O SHA entregue é o último commit que toca este arquivo.
- **Contrato:** [contrato.md](contrato.md) v1 e [rosto.openapi.json](rosto.openapi.json), gerado por `scripts/contratos.py rosto`.
- **Arquivos:** `studio/faces.py` e `test_faces.py` (novos), `studio/server.py`, `studio/Dockerfile`, `studio/.gitignore`, `tests/run_wsl.sh`, `tests/docker_studio.py`, `tests/bench/`, `docs/`.
- **Testes:** `bash tests/run_wsl.sh` antes: 9 suítes verdes. Depois: 10 suítes verdes, com `studio:faces` (16 testes).
- **Modelos reais:** medições em [../rostos/decisoes.md](../rostos/decisoes.md).
- **Hardware:** nenhum teste com webcam ou pessoas.
- **Permissões e retenção:** recurso desligado por padrão; `faces.bin` cifrado, sem fotos. Sem dependência Python nova; dois modelos, 39 MB.
- **Reversão:** voltar a versão basta, pois `settings.bin` não mudou. Não executada com a 1.1.0 real.
- **Bloqueio:** imagem Docker não construída, porque o Docker Desktop estava fechado.

## 25/12/2026 · Acesso à Platform e formato dos eventos

- **Branch:** `main`. O SHA entregue é o último commit que toca este arquivo.
- **Contrato:** v2, com acesso e eventos: [eventos.openapi.json](eventos.openapi.json) e [eventos.exemplo.json](eventos.exemplo.json). Gere de novo com `scripts/contratos.py`.
- **Arquivos:** `backend/app/core/auth.py`, `errors.py`, `accounts.py`, `api/v1/auth.py`, `api/v1/events.py`, `models/events.py`, migração `004`; ajustes em chat, devices, health, router, orquestrador, Compose e Studio (`DOMUS_TOKEN`).
- **Integrado:** simuladores (`d2ba7fc`), com os testes `tests/cx` no `run_wsl.sh`.
- **Permissões:** detalhes em [../acesso/](../acesso/README.md). Dependências só de teste: `pgserver` e `alembic`.
- **Reversão:** migração desfeita e refeita em PostgreSQL temporário, com os dados antigos intactos.
- **Pendências:** Docker não executado; padrão `AUTH_REQUIRED=false`; Platform sem modo local estrito.

## 25/12/2026 · Histórico de eventos

- **Contrato:** v3.
- **Arquivos:** `backend/app/services/event_sources.py`, `history.py`, `history_query.py`, `workers/history_worker.py`, `api/v1/events.py`, `api/v1/chat.py`, migração `005`, Compose.
- **Testes:** `backend/tests/test_history.py`, 18 testes em PostgreSQL 16, com o Frigate simulado no transporte HTTP. O formato foi lido no código do Frigate 0.18.4.
- **Hardware e serviço real:** nenhum Frigate nem câmera.
- **Permissões e retenção:** [../eventos/](../eventos/README.md). Dependência nova: `tzdata`.
- **Reversão:** migração 005 desfeita e refeita com os dados antigos intactos.

## 25/12/2026 · Memória, sugestões, avisos e voz

- **Contrato:** v4.
- **Arquivos:** `backend/app/services/facts.py`, `proposals.py`, `alerts.py`, `ha_reader.py`, `vocabulary.py`, `agents/shortcuts.py`, `workers/home_worker.py`, rotas `facts`, `proposals`, `alerts`, migrações `006` e `007`.
- **Testes:** `test_facts.py` e `test_home.py`, 11 cada, em PostgreSQL 16; Home Assistant simulado no HTTP.
- **Medições:** [voz](../voz/decisoes.md) e [memória](../memoria/discovery/D01-graphiti.md).
- **Permissões e retenção:** [memoria/](../memoria/README.md) e [sugestoes/](../sugestoes/README.md). Avisos por 30 dias. Nenhuma dependência nova em produção.
- **Reversão:** migrações desfeitas até a 003 e refeitas com os dados antigos intactos.
- **Pendências:** Docker, Home Assistant, Frigate e áudio reais.

## 25/12/2026 · Vozes no Studio, segunda sugestão e resumo dos avisos

- **Contrato:** v5.
- **Arquivos:** `studio/speakers.py`, `studio/web/speakers.js`, `studio/server.py`, `studio/faces.py` (cadastro compartilhado), `backend/app/services/proposals.py`, `alerts.py`.
- **Testes:** `studio/test_speakers.py` (14), `test_home.py` (13), `check_panel.py` e `check_home.py`. Modelo real em [vozes](../vozes/decisoes.md).
- **Permissões e retenção:** vozes desligadas por padrão, em `speakers.bin` cifrado, sem gravações. Dependência nova: `onnxruntime`.
- **Reversão:** voltar a versão basta; o arquivo novo é ignorado e `settings.bin` não mudou.
- **Pendências:** Docker, pessoas ao microfone.
