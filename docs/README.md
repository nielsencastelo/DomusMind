# Documentação do DomusMind

| Módulo | Pasta | Código | Situação |
|---|---|---|---|
| Studio: painel, ponte de voz e componente do Home Assistant | [studio/](studio/README.md) | `studio/`, `custom_components/domusmind/`, `tests/` | 1.1 implementada, sem validação física |
| Rostos: cadastro e identificação | [rostos/](rostos/README.md) | `studio/faces.py`, rotas `/faces` | pronto; falta testar com pessoas |
| Acesso à Platform | [acesso/](acesso/README.md) | `backend/app/core/auth.py` | pronto no servidor, desligado por padrão |
| Histórico de eventos | [eventos/](eventos/README.md) | `backend/app/services/history*.py`, `event_sources.py` | pronto no servidor, desligado por padrão |
| Contrato entre servidor e interface | [implementacao/](implementacao/contrato.md) | rotas, exemplos e registros | em andamento |
| **Comece aqui: guia de uso** | [guia/](guia/README.md) | português, inglês e espanhol | instalação, conversa e aparelhos |
| **Alexa: configurar e usar** | [alexa/](alexa/README.md) | guia do usuário; resumo na tela Ajuda do painel | testado com Alexa simulada |
| Alexa pela KingHost | [kinghost/](kinghost/README.md) | `kinghost/`, `studio/relay_agent.py` | testada com simulação; falta publicar |
| Entrega da voz 1.1 | [voice-1.1/](voice-1.1/HANDOFF.md) | guias, validação e reversão | revisada; faltam os testes físicos |
| Backend | [backend/](backend/VOZ_1_1.md) | `backend/` | consulta sem ações e seleção de câmera |
| Projeto original | [ARCHITECTURE.md](ARCHITECTURE.md) | `backend/`, `frontend/` | descrição de abril de 2026 |
