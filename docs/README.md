# Documentação do DomusMind

| Módulo | Pasta | Código | Situação |
|---|---|---|---|
| Studio: painel, ponte de voz e componente do Home Assistant | [studio/](studio/README.md) | `studio/`, `custom_components/domusmind/`, `tests/` | 1.1 implementada, sem validação física |
| **As IAs do projeto e o modo local** | [ia/](ia/README.md) | `studio/local_voice.py`, `chat.py` | modo local testado nesta máquina; Docker não executado |
| **Rotinas: ficar de olho nas câmeras, avisar e agir na hora certa** | [rotinas/](rotinas/README.md) | `studio/routines.py`, `people.py`, tela Rotinas | testado com simulação e Gemini real; falta testar com pessoas e câmeras |
| Rostos: cadastro e identificação | [rostos/](rostos/README.md) | `studio/faces.py`, rotas `/faces` | pronto; falta testar com pessoas |
| Vozes: quem está falando | [vozes/](vozes/README.md) | `studio/speakers.py`, rotas `/speakers` | experimental; falta testar com pessoas |
| **Luzes e tomadas sem abrir o Home Assistant** | [casa/](casa/README.md) | `studio/house.py`, `radar.py`, rotas `/ha` | testado com Home Assistant real, sem aparelho físico |
| Acesso à Platform | [acesso/](acesso/README.md) | `backend/app/core/auth.py` | pronto, desligado por padrão |
| Histórico de eventos | [eventos/](eventos/README.md) | `backend/app/services/history*.py`, `event_sources.py` | pronto, desligado por padrão |
| Memória por pessoa | [memoria/](memoria/README.md) | `backend/app/services/facts.py` | pronta; exige conta |
| Sugestões e avisos | [sugestoes/](sugestoes/README.md) | `backend/app/services/proposals.py`, `alerts.py` | prontos; falta Home Assistant real |
| Voz na Platform | [voz/](voz/README.md) | `backend/app/services/vocabulary.py`, `agents/shortcuts.py` | medida com fala sintética |
| **Operar a Platform** | [implementacao/operacao.md](implementacao/operacao.md) | instalar, desligar, voltar atrás, licenças | Docker ainda não executado |
| Contrato entre servidor e interface | [implementacao/](implementacao/contrato.md) | rotas, exemplos, registros e testes | versão 4 |
| **Comece aqui: guia de uso** | [guia/](guia/README.md) | português, inglês e espanhol | instalação, conversa e aparelhos |
| **Alexa: configurar e usar** | [alexa/](alexa/README.md) | guia do usuário; resumo na tela Ajuda do painel | testado com Alexa simulada |
| Alexa pela KingHost | [kinghost/](kinghost/README.md) | `kinghost/`, `studio/relay_agent.py` | testada com simulação; falta publicar |
| Entrega da voz 1.1 | [voice-1.1/](voice-1.1/HANDOFF.md) | guias, validação e reversão | revisada; faltam os testes físicos |
| Backend | [backend/](backend/VOZ_1_1.md) | `backend/` | consulta sem ações e seleção de câmera |
| Projeto original | [ARCHITECTURE.md](ARCHITECTURE.md) | `backend/`, `frontend/` | descrição de abril de 2026 |
