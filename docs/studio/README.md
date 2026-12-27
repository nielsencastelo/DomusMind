# Studio

Local dashboard (port 8787) and voice bridge (port 8011). Authority: tests > code > documentation.

**Status on December 27, 2026:** version 1.6.0. Version 1.1 was implemented and tested with simulations. Docker, Ollama, a USB webcam, and [Hikvision and Yoosee cameras](cameras.md) were tested for real.
The real Gemini was tested with synthetic voice and images. An Echo and the household's Home Assistant are still pending.

| Document | Content |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | Invariants; read before making changes |
| [banco.md](banco.md) | Database, `.env` starting point and first use |
| [cameras.md](cameras.md) | Connect IP cameras, including Yoosee |
| [conversa.md](conversa.md) | Voice chat and demo script |
| [aparelhos.md](aparelhos.md) | Control lights and smart plugs, including Sonoff |
| [arquitetura.md](arquitetura.md) | Code map and request flow |
| [decisoes.md](decisoes.md) | What changed and why |
| [limitacoes.md](limitacoes.md) | Known limits |
| [Bridge contract](../voice-1.1/CONTRATO_V2.md) | Fields, states, codes and retries |
| [Validation](../voice-1.1/VALIDACAO.md) | T01–T16, measurements and environments |

Use and installation: [LEIA_PRIMEIRO.md](../../LEIA_PRIMEIRO.md).
