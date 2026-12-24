# Divisão de trabalho: Claude Code e Codex na mesma pasta

Regra: cada arquivo tem um só dono. Quem precisar mudar arquivo do outro anota em "Pedidos" e não edita.
Ninguém faz commit, stash, checkout, reset, clean ou troca de branch enquanto os dois trabalham.

| Dono | Arquivos |
|---|---|
| Claude Code | `studio/**`, `custom_components/**`, `integrations/**`, `tests/**`, `docs/studio/**`, `docs/voice-1.1/**`, `docs/README.md`, `LEIA_PRIMEIRO.md` |
| Codex | `backend/**`, `frontend/**`, `docs/backend/**` |

## Tarefas do Codex agora (parte da fase F3)

1. `backend/app/api/v1/vision.py` e `backend/app/services/vision_service.py`: cômodo ou câmera citado e
   inexistente deve dar erro claro (404 na rota), nunca cair na câmera padrão. Sem nome, a padrão continua.
   Atenção: `/stream/{room}` está declarada antes de `/stream/default`; sem trocar a ordem, a correção
   quebraria `/stream/default`.
2. `backend/app/agents/orchestrator.py`, `_run_vision`: o nome extraído pode ser de câmera ou de cômodo; só
   aceitar se aparecer na fala do usuário.
3. `POST /api/v1/chat/query`: mesmo contrato de `/api/v1/chat`, sem nunca executar a ação de luz
   (`_run_ha`). O Studio já chama essa rota no modo só de consulta.
4. Testes em `backend/tests/`, sem câmera, sem dispositivo real e sem chamada a provedor externo.

A revisão do Prompt B começa quando existir `docs/voice-1.1/HANDOFF.md`.

## Pedidos entre agentes

(nenhum)
