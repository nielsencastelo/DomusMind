# Documentação do DomusMind

| Módulo | Pasta | Código | Situação |
|---|---|---|---|
| Studio: painel, ponte de voz e componente do Home Assistant | [studio/](studio/README.md) | `studio/`, `custom_components/domusmind/`, `tests/` | 1.1 implementada, sem validação física |
| Rostos: cadastro e identificação | [rostos/](rostos/README.md) | `studio/faces.py`, rotas `/faces` | servidor pronto; falta a tela |
| Acesso à Platform | [acesso/](acesso/README.md) | `backend/app/core/auth.py` | pronto no servidor, desligado por padrão |
| Trabalho em paralelo Claude Code e Codex | [implementacao/](implementacao/contrato.md) | [plano](DOMUSMIND_IMPLEMENTACAO_CLAUDE_CODE_CODEX.md) | em andamento |
| **Comece aqui: guia de uso** | [guia/](guia/README.md) | português, inglês e espanhol | instalação, conversa e aparelhos |
| **Alexa: configurar e usar** | [alexa/](alexa/README.md) | guia do usuário; resumo na tela Ajuda do painel | testado com Alexa simulada |
| Alexa pela KingHost | [kinghost/](kinghost/README.md) | `kinghost/`, `studio/relay_agent.py` | testada com simulação; falta publicar |
| Entrega da voz 1.1 | [voice-1.1/](voice-1.1/HANDOFF.md) | guias, validação e reversão | revisada; faltam os testes físicos |
| Backend | [backend/](backend/VOZ_1_1.md) | `backend/` | consulta sem ações e seleção de câmera |
| Projeto original | [ARCHITECTURE.md](ARCHITECTURE.md) | `backend/`, `frontend/` | descrição de abril de 2026 |
