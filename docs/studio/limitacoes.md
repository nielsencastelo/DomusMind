# Limitações

- 🔴 Imagem Docker da 1.1 não construída nem testada.
- 🔴 Nenhum Echo, satélite, câmera real, Sonoff ou áudio foi testado.
- O modelo padrão, `gemma3:4b`, precisa estar instalado; senão, escolha outro no painel.
- Sem terminal Alexa cadastrado, a v1 aceita qualquer aparelho liberado na Lambda. O painel avisa.
- Instalações atualizadas não recebem `ASSIST_TOKEN` automaticamente. Sem ele, o `VOICE_TOKEN` atende todos os terminais.
- O Assist por texto não informa dispositivo; só faz perguntas gerais, e se essa opção estiver ativa.
- Tarefas, memória e último contato dos terminais ficam em RAM: um reinício apaga tudo.
- Rotas são escolhidas por frases em português. Uma construção incomum pode virar pergunta geral.
- `settings.v1.bak` guarda só a primeira migração. Veja [ROLLBACK.md](../voice-1.1/ROLLBACK.md).
- YOLO não foi avaliado.
