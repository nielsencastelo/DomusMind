# Limitações

- Docker validado com rede isolada e dados temporários. A instalação da casa continua pendente.
- 🔴 Nenhum Echo, satélite, câmera RTSP real, Sonoff ou áudio foi testado. Uma webcam USB real foi testada.
- O modelo padrão é `gemma3:4b`. Se não estiver instalado, a Central pede outro.
- Modelos pequenos erram na câmera. No teste real, dois quadros receberam respostas diferentes sobre haver uma caixa.
- Até o primeiro cadastro Alexa, a v1 aceita texto local de aparelhos liberados na Lambda. Visão exige cadastro.
- Instalações atualizadas não recebem `ASSIST_TOKEN` automaticamente. Sem ele, o `VOICE_TOKEN` atende todos os terminais.
- O Assist por texto não informa dispositivo; só faz perguntas gerais, e se essa opção estiver ativa.
- Tarefas, memória e último contato dos terminais ficam em RAM: um reinício apaga tudo.
- Rotas são escolhidas por frases em português. Uma construção incomum pode virar pergunta geral.
- `settings.v1.bak` guarda a migração mais recente. Backups antigos recebem um sufixo. Veja [ROLLBACK.md](../voice-1.1/ROLLBACK.md).
- YOLO não foi avaliado.
