# Documentação do DomusMind

| Módulo | Pasta | Código | Situação |
|---|---|---|---|
| Studio: painel, ponte de voz e componente do Home Assistant | [studio/](studio/README.md) | `studio/`, `custom_components/domusmind/`, `tests/` | 1.1 implementada, sem validação física |
| **As IAs do projeto e o modo local** | [ia/](ia/README.md) | `studio/local_voice.py`, `chat.py` | modo local testado nesta máquina; Docker não executado |
| **Rotinas: ficar de olho nas câmeras, avisar e agir na hora certa** | [rotinas/](rotinas/README.md) | `studio/routines.py`, `people.py`, tela Rotinas | testado com simulação e Gemini real; falta testar com pessoas e câmeras |
| **Lembrar: memória e histórico da casa** | [lembrar/](lembrar/README.md) | `studio/recall.py`, `bank.py`, `meaning.py`, tela Memória | PostgreSQL com pgvector; testado com simulação e Gemini real |
| **Studio e Platform: o que fica e o que vem** | [avaliacao-studio-platform.md](avaliacao-studio-platform.md) | — | Platform removida; tag `platform-2.0.5` |
| Rostos: cadastro e identificação | [rostos/](rostos/README.md) | `studio/faces.py`, rotas `/faces` | pronto; falta testar com pessoas |
| Vozes: quem está falando | [vozes/](vozes/README.md) | `studio/speakers.py`, rotas `/speakers` | experimental; falta testar com pessoas |
| **Luzes e tomadas sem abrir o Home Assistant** | [casa/](casa/README.md) | `studio/house.py`, `radar.py`, rotas `/ha` | testado com Home Assistant real, sem aparelho físico |
| Contrato entre servidor e interface | [implementacao/](implementacao/contrato.md) | rotas, exemplos, registros e testes | versão 4 |
| **Comece aqui: guia de uso** | [guia/](guia/README.md) | português, inglês e espanhol | instalação, conversa e aparelhos |
| **Alexa: configurar e usar** | [alexa/](alexa/README.md) | guia do usuário; resumo na tela Ajuda do painel | testado com Alexa simulada |
| Alexa pela KingHost | [kinghost/](kinghost/README.md) | `kinghost/`, `studio/relay_agent.py` | testada com simulação; falta publicar |
| Entrega da voz 1.1 | [voice-1.1/](voice-1.1/HANDOFF.md) | guias, validação e reversão | revisada; faltam os testes físicos |
