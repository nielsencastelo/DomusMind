<div align="center">

# DomusMind

**A private-by-default smart-home assistant: voice, cameras and local AI, on your own hardware.**

![Studio](https://img.shields.io/badge/Studio-1.1.0-5eead4)
![Platform](https://img.shields.io/badge/Platform-2.0.5-5eead4)
![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776ab)
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-custom%20component-41bdf5)
![Ollama](https://img.shields.io/badge/AI-Ollama%20%7C%20Gemini-111827)

[Quick start](#quick-start) · [Architecture](#architecture) · [Voice](#voice) · [Documentation](#documentation) · [Português](docs/guia/pt-BR.md) · [Español](docs/guia/es.md)

</div>

![DomusMind Studio showing a simulated camera and the assistant](studio/painel.png)

<sub>DomusMind Studio with the built-in synthetic camera.</sub>

## Overview

DomusMind lets you ask questions about your home and get answers from an AI model you control. Ask by typing in a local panel, by
voice through an Echo, or through Home Assistant. Images are captured on demand, analysed by a local model by default, and never
written to disk.

The repository holds two applications that run independently:

| Application | What it is | Start here if |
| --- | --- | --- |
| **Studio** (`studio/`) | One container with a local panel and a voice bridge | you want cameras, voice and local AI working quickly |
| **Platform** (`backend/`, `frontend/`) | Full stack with agents, long-term memory, RAG and an operations console | you want to build on multi-agent workflows |

## Features

- **Local AI first.** Text and vision through Ollama. Gemini is optional, and sending images to it requires explicit permission.
- **Strict local mode.** Blocks the Studio's own outbound internet requests.
- **On-demand vision.** Hikvision and other RTSP cameras, plus the browser webcam. One frame per question.
- **Hands-free conversation.** Talk to the panel: it listens, looks through the webcam and answers with a natural voice (Gemini API).
- **Three languages.** Panel, answers and device commands in English, Portuguese and Spanish.
- **Device control.** Lights and plugs through Home Assistant, including Sonoff. Fixed rules decide, never the model.
- **Voice elsewhere.** Alexa skill or Home Assistant Assist agent.
- **Per-terminal permissions.** Each voice device has its own cameras, rights and instant revocation.
- **Predictable actions.** Cameras and devices are chosen by fixed rules, not by the model. Text inside an image cannot trigger anything.
- **Encrypted settings.** Credentials are encrypted at rest; upgrades keep an encrypted backup for rollback.
- **Local face recognition.** Optional and consent-based in the Studio. It greets people; it never unlocks anything.
- **Event history.** Ask *"what happened in the yard in the last two hours?"*, answered from Frigate with times and coverage.
- **Memory you control.** Say "remember that…", correct it or erase it. Personal facts are visible only to their owner.
- **Reviewable suggestions and alerts.** Simulate, approve and export automations. The platform never installs or runs them.
- **Agent platform.** LangGraph routing, per-agent model selection, pgvector memory and Celery workers.

## Architecture

```mermaid
flowchart LR
    subgraph Voice
        echo["Echo + Alexa skill"]
        assist["Home Assistant Assist"]
    end
    subgraph Home["Your computer"]
        relay["Relay agent"]
        studio["DomusMind Studio<br/>panel :8787 · voice bridge :8011"]
        ollama["Ollama"]
        platform["Platform (optional)<br/>FastAPI · LangGraph · Next.js"]
    end
    site["Django relay<br/>your web hosting"]
    cameras["RTSP cameras"]
    gemini["Gemini (optional)"]

    echo --> site
    relay -- "outbound HTTPS only" --> site
    relay --> studio
    assist --> studio
    studio --> cameras
    studio --> ollama
    studio -. "only if allowed" .-> gemini
    studio -. "optional" .-> platform
```

With the relay, the home computer opens every connection, so no home port is exposed. Only text crosses the internet.

## Quick start

**Requirements:** Docker Desktop, or Docker Engine with Compose, and either a [Gemini key](https://aistudio.google.com/apikey) or
[Ollama](https://ollama.com) with a vision-capable model.

```bash
git clone https://github.com/nielsencastelo/DomusMind.git
```

| Windows | Linux or WSL |
| --- | --- |
| Double-click `INICIAR.bat` | `bash iniciar.sh` |

The panel opens at <http://localhost:8787> and walks you through choosing the AI, talking by voice and adding devices.

**User guide:** [English](docs/guia/en.md) · [Português](docs/guia/pt-BR.md) · [Español](docs/guia/es.md). To upgrade from 1.0, see
[LEIA_PRIMEIRO.md](LEIA_PRIMEIRO.md).

> [!IMPORTANT]
> Back up `studio/.env`. It holds the key that decrypts your saved settings.

## Voice

| Route | What you need | Guide |
| --- | --- | --- |
| In the panel | A Gemini API key and a microphone | [conversa.md](docs/studio/conversa.md) |
| Alexa through your own server | A VPS with Docker, or a Python host such as KingHost | [docs/alexa](docs/alexa/README.md) |
| Alexa through AWS Lambda | AWS account and a protected tunnel | [ALEXA.md](docs/voice-1.1/ALEXA.md) |
| Home Assistant Assist | Home Assistant; tested with 2026.10.4 | [INSTALACAO_HA.md](docs/voice-1.1/INSTALACAO_HA.md) |

On an unmodified Echo, start with *"Alexa, abrir Central Domus"*. Existing Alexa devices and routines keep working outside the skill.
The **Ajuda** screen in the panel lists the phrases and shows which setup steps are done.

<details>
<summary><strong>Running the full platform</strong></summary>

```bash
cp .env.example .env        # set DB_PASSWORD, REDIS_PASSWORD and at least one model provider
docker compose up -d --build
```

| Service | Address |
| --- | --- |
| Console | <http://localhost> or <http://localhost:3000> |
| API documentation | <http://localhost:8000/docs> |
| Health | <http://localhost:8000/api/v1/health> |
| Home Assistant | <http://localhost:8123> |

Database migrations run when the backend starts. `docker compose down` stops the stack; adding `-v` **permanently deletes** the
databases and the Home Assistant configuration.

| Area | Technology |
| --- | --- |
| Agents | LangGraph, with the provider set per agent: Ollama, Gemini, OpenAI or Claude |
| Vision | Gemini Vision, with YOLO and OpenCV as local fallback |
| Speech | faster-whisper and Coqui XTTS v2 |
| Memory | PostgreSQL with pgvector, and Redis |
| Workers | Celery: Home Assistant sync, camera monitoring, memory consolidation, event history and alerts |
| Console | Next.js 15 and React 19 |

`TORCH_DEVICE=auto` uses CUDA when it is available and falls back to the CPU. See [ARCHITECTURE.md](docs/ARCHITECTURE.md) and
[.env.example](.env.example).

</details>

## Security

- The Studio ports, 8787 and 8011, listen on `127.0.0.1` only. **Do not publish the panel, the cameras or Ollama.**
- The platform publishes ports to the network and its login is **off by default**. Create an account and set `AUTH_REQUIRED=true`
  ([guide](docs/acesso/README.md)), and keep it on a trusted network.
- History, memory, suggestions and alerts always require an account, even with the login off.
- A recognised face or voice never grants access.
- Alexa always uses the internet, even when the model is local.
- A voice device identifies the device, not the person speaking.
- Do not use AI image analysis as a security or safety system.

## Testing

```bash
bash tests/run_wsl.sh
```

The suites cover the Studio, the Home Assistant component, the Alexa relay and the backend routes. They use simulated cameras,
models and devices. Environment setup is in [VALIDACAO.md](docs/voice-1.1/VALIDACAO.md); browser tests, results and a five-minute demo are in
[testes.md](docs/implementacao/testes.md).

## Project status

| Area | Status |
| --- | --- |
| Studio 1.1, Docker image, upgrade and rollback | Tested with synthetic data |
| Home Assistant component | Tested against the real Home Assistant core, without audio |
| Alexa relay | Tested end to end with a simulated Alexa and a real local model; not yet deployed |
| USB webcam | Tested with one physical camera and four local models |
| Event history, memory, suggestions and alerts | Tested with PostgreSQL, Chrome and simulated Frigate and Home Assistant; not with real ones or in Docker |
| Face recognition | Tested with the real models on a public dataset; not yet with people |
| Physical Echo, RTSP cameras and relays | Pending validation |

## Repository layout

```text
studio/               Panel, voice bridge, relay agent and Alexa skill files
kinghost/             Django relay for web hosting
custom_components/    Home Assistant conversation agent
backend/  frontend/   Full platform: FastAPI and Next.js
tests/                Integration, panel, relay and upgrade tests
docs/                 Guides, invariants and design decisions
```

## Documentation

| Document | Content |
| --- | --- |
| [LEIA_PRIMEIRO.md](LEIA_PRIMEIRO.md) | Installation and upgrade, in Portuguese |
| [docs/alexa](docs/alexa/README.md) | Setting up and using Alexa, in Portuguese |
| [docs/README.md](docs/README.md) | Documentation index |
| [docs/memoria](docs/memoria/README.md), [docs/sugestoes](docs/sugestoes/README.md), [docs/eventos](docs/eventos/README.md) | Memory, suggestions and alerts, event history |
| [CONTRATO_V2.md](docs/voice-1.1/CONTRATO_V2.md) | Voice bridge API |
| [ROLLBACK.md](docs/voice-1.1/ROLLBACK.md) | Returning to 1.0 |
| [REUSO.md](docs/voice-1.1/REUSO.md) | Third-party reuse and licenses |

## Contributing

Issues and pull requests are welcome. Read the *nao-quebrar.md* file of the module you are changing, run the test suites, and never
include credentials, camera images or household data.

## License

MIT. Developed by Nielsen Castelo Damasceno Dantas and contributors. Test code adapted from
[echo-dot-assist](https://github.com/Gamer92000/echo-dot-assist) keeps its own [MIT notice](tests/compat/echo_dot_assist/LICENSE.echo-dot-assist).
