# Base de comparação (F0)

Medido em 24/12/2026, antes de alterar o código. Base do Git: `68876a4`.

## Ambiente

| Item | Valor |
|---|---|
| Sistema | Windows 11 Pro for Workstations, WSL2 com Ubuntu 24.04 |
| GPU | RTX A2000 12 GB |
| Python | 3.12.3 no WSL para o Studio |
| Docker Compose | v5.3.1. Docker Desktop desligado e mantido assim, para não reiniciar contêineres existentes |
| Ollama | ativo no Windows, porta 11434. `gemma3:4b`, padrão do Studio 1.0, não está instalado |
| Home Assistant | nenhuma instância ativa em 8123 |
| Portas 8787, 8011, 8000, 8123 e 3000 | livres |

## Suíte original

`studio/test_studio.py`, em ambiente isolado no WSL: **11 de 11, em 4,010 s**. O arquivo não foi alterado na 1.1.

## Comportamento da 1.0

| Tema | O que havia | Como foi levantado |
|---|---|---|
| Contexto entre terminais | Memória separada por aparelho, provedor e modelo; sem conceito de conversa | leitura do código |
| Resultado por voz | Só a última tarefa de cada aparelho; reenvio do mesmo pedido não era reconhecido | leitura do código |
| Câmera | Uma única RTSP, usada para qualquer cômodo citado | leitura do código |
| Câmera inexistente no backend | Nome desconhecido caía na câmera padrão | leitura do código |
| Chat original pelo Studio | Só havia a rota capaz de acionar dispositivos | leitura do código |
| `/ask` com `gemma4:e4b` | 0 de 5 em texto e 0 de 6 em imagem, todas "Resposta vazia"; p50 de 3656 e 3421 ms | medido com Ollama real |

A última linha tem causa conhecida: modelos com raciocínio gastavam o limite de saída antes de responder.
A 1.1 envia `think: false`. A comparação completa está em [VALIDACAO.md](VALIDACAO.md#medições).
