# Voz na Platform

Transcrição, comandos conhecidos e o painel de conversa. A voz do Studio está em [studio/conversa.md](../studio/conversa.md); a da Alexa, em [alexa/](../alexa/README.md).

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Medições, o que foi avaliado e o que falta |

| Código | Papel |
|---|---|
| `backend/app/services/vocabulary.py` | Nomes da casa para a transcrição e filtro de ruído |
| `backend/app/services/audio_service.py` | faster-whisper, carregado uma vez |
| `backend/app/agents/shortcuts.py` | "Apague a luz da sala" sem modelo de linguagem |
| `frontend/src/components/avatar.tsx` | Avatar |

## O que passa pela nuvem

| Caminho | Internet | Observação |
|---|---|---|
| Skill Alexa | **Sempre** | A Amazon recebe e transcreve o áudio, mesmo com modelo local |
| Conversa por voz do Studio | **Sempre** | Usa o Gemini |
| Home Assistant Assist | Não, se fala, modelo e síntese forem locais | Confira os três no pipeline do Assist |
| Chat da Platform | Depende de `LLM_FALLBACK_CHAIN` | O padrão começa pelo Gemini. A tela mostra o provedor de cada resposta |
| Transcrição da Platform | Não | faster-whisper no computador; o modelo é baixado no primeiro uso |

Para a Platform responder só no computador: `LLM_FALLBACK_CHAIN=local` e `EMBEDDING_PROVIDER` diferente de `google`. A pesquisa na web continua
existindo quando pedida.

## Avatar

Opcional, em **Chat**: desligado, sem movimento ou com movimento. É um desenho próprio em SVG, sem GPU nem biblioteca. A boca acompanha o volume da
fala. Quem pede menos movimento no sistema recebe a versão parada.
