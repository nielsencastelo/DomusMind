<div align="center">

<img src="docs/assets/domusmind-home.png" width="100%" alt="DomusMind — a connected home at dusk, with a lit office and a cat in the yard">

# Ask your home what happened.

**See what’s on camera, find out what you missed, and turn on the office light.**<br>
DomusMind brings local AI, cameras and Home Assistant together on your computer.

[**Try Studio**](#quick-start) · [**Explore Platform**](#platform) · [**View benchmarks**](#benchmarks) · [**Documentation**](#documentation)

[English](docs/guia/en.md) · [Português do Brasil](docs/guia/pt-BR.md) · [Español](docs/guia/es.md)

</div>

> **“What happened in the yard in the last two hours?”**<br>
> A cat appeared at 1:15 pm. The camera records cover only part of those two hours, so there may have been other events.

![Simulated timeline from noon to 2 pm. Coverage runs from 1 to 1:30 pm, with a cat detected at 1:15 pm.](docs/assets/yard-timeline.svg)

That’s a [reproducible Platform demo](docs/implementacao/testes.md) with two simulated homes. Open the evidence to see the time, camera and source. The second home’s event stays out of the answer. With your own setup, [Frigate](docs/eventos/README.md) supplies the detections.

| Start with | What you can do | What you need |
| --- | --- | --- |
| **[Studio 1.1](#quick-start)** | Ask about a snapshot, talk to the assistant or control an approved light. | Docker and a local model or Gemini. Try the built-in scene without a camera. |
| **[Platform 2.0.5](#platform)** | Search past events, manage personal memory and review automation suggestions. | The separate application stack, an account and a source for the features you enable. |

The two applications run independently. **Studio is the easiest place to start.**

## Quick start

Try a local vision model with a drawing of a box on a table. You can run this first test without a cloud key, a physical camera or a Home Assistant installation.

1. Start Docker Desktop, or Docker Engine with Compose on Linux. Install [Ollama](https://ollama.com) and start it on the same computer.
2. Download a vision model and get the project.

   ```bash
   ollama pull qwen3.5:4b
   git clone https://github.com/nielsencastelo/DomusMind.git
   cd DomusMind
   ```

3. On **Windows**, double-click `INICIAR.bat`. On **Linux or WSL**, run `bash iniciar.sh`.
4. Open [Studio on localhost](http://localhost:8787). If prompted, use the `ADMIN_TOKEN` from `studio/.env`. Select your language and choose the downloaded model for vision.
5. Go to **Vision → Compare providers → Test Ollama**. Studio sends a drawing to the local model and asks whether there’s a box on the table. Check the answer against the picture.

**Ready for a real scene?** Select your webcam, capture a frame and ask *“What’s on my desk?”* You choose when to capture and send a frame. Studio also supports Hikvision and other RTSP cameras.

<details>
<summary><strong>See the Studio panel with the simulated camera</strong></summary>

![Studio in Portuguese, showing a simulated tabletop camera, the local vision model and chat controls](studio/painel.png)

</details>

<details>
<summary><strong>Connect the office light through Home Assistant</strong></summary>

If you already run Home Assistant, use that instance. To start the bundled one, run `.\INICIAR.bat -Casa` in PowerShell or `bash iniciar.sh --casa` on Linux. Open [Home Assistant](http://localhost:8123), add the light and test it there first.

In Studio, open **Automation**, connect Home Assistant, select the light and give it the room name **Office**. Authorize the device and enable switching in **Assistant**. Then try *“Turn on the office light.”* Fixed rules match the request to an approved device. A command written on a sign in a camera image cannot switch a light.

[Step-by-step setup](docs/guia/en.md#4-lights-and-plugs-optional)

</details>

> [!IMPORTANT]
> Back up `studio/.env` privately. It holds the key that unlocks saved settings. For an existing installation, follow the [upgrade guide](LEIA_PRIMEIRO.md).

## Voice

**Prefer to speak?** Choose the route that matches the equipment you have and where you want your audio processed.

| Route | Where it runs | Get started |
| --- | --- | --- |
| **Home Assistant Assist** | Can run locally with local speech recognition, synthesis and model configuration. | [Connect the conversation agent](docs/voice-1.1/INSTALACAO_HA.md) |
| **Studio hands-free conversation** | Uses a microphone and Gemini. Audio goes to Google. Camera input is optional. | [Set up voice in the panel](docs/studio/conversa.md) |
| **Amazon Echo** | The custom Alexa skill uses Amazon’s cloud and requires internet access. The model can run at home. | [Hosted relay](docs/alexa/README.md) or [AWS Lambda](docs/voice-1.1/ALEXA.md) |

The included Alexa skill speaks Brazilian Portuguese. After setup, say **“Alexa, abrir Central Domus.”** The skill runs alongside existing Alexa routines. Open **Help** in Studio for supported phrases and setup checks.

## Architecture

![Studio connects locally to a browser, Assist, Ollama, IP cameras and Home Assistant. Alexa and optional Gemini use the internet.](docs/assets/domusmind-routes.svg)

With the hosted relay, the agent at home initiates the HTTPS connection. The relay exchanges text with Studio, keeping camera frames off the relay. You can run Studio without either internet route.

- **Local inference** — Ollama handles text and vision. Studio’s strict local mode blocks its own outbound internet requests. Gemini image sharing requires separate permission.
- **Device access** — Assign cameras and permissions to each voice terminal. Revoke a terminal without changing the others.
- **[Optional face recognition](docs/rostos/uso.md)** — Enroll with consent, review the list and delete a profile at any time. Studio stores encrypted face templates locally. Recognition never grants access.
- **[Optional speaker recognition](docs/vozes/README.md)** — Experimental. Enroll by reading three sentences aloud and Domus can call you by name in the voice conversation. Voice templates are encrypted and stay local. A recognized voice never grants access.

## Platform

Use the full stack when you want the assistant to work with records collected over time. Each person signs in to their own account.

| Try this | What happens |
| --- | --- |
| [**“What happened in the yard?”**](docs/eventos/README.md) | The history service looks up authorized Frigate events, shows local times and flags gaps in coverage. |
| [**“Remember that I prefer the office lights dim.”**](docs/memoria/README.md) | Review, correct or erase personal facts. Shared terminals cannot retrieve personal memories. |
| [**Review a rule for outdoor lights at dawn or dusk.**](docs/sugestoes/README.md) | Inspect the affected devices, simulate the rule, then approve or reject it. Approval lets you export a proposal. It never installs or runs it. |
| [**Preview an alert.**](docs/sugestoes/README.md) | Choose whether to receive alerts and configure quiet hours before enabling them. A local model can summarize unread alerts. |

<details>
<summary><strong>Run Platform with Docker Compose</strong></summary>

> [!WARNING]
> Platform publishes network ports and login is **off by default**. Use a trusted, isolated network for setup. History, personal memory, suggestions and alerts require an account even when general login is off.

The current Compose file requests a GPU. Review [operations and rollback](docs/implementacao/operacao.md) before starting. The latest Platform features have been tested with a temporary PostgreSQL database and Chrome. The full updated Docker deployment still awaits validation.

1. From the repository root, copy [`.env.example`](.env.example) to `.env`. Set strong `DB_PASSWORD` and `REDIS_PASSWORD` values and update `DATABASE_URL` and `REDIS_URL` to match. Configure the model provider you want to use.
2. Start the stack and create an administrator. Replace `YOUR_NAME` with the account name.

   ```bash
   docker compose up -d --build
   docker compose exec backend python -m app.accounts criar YOUR_NAME --admin
   ```

3. Set `AUTH_REQUIRED=true` in the root `.env`, configure allowed origins as described in the [access guide](docs/acesso/README.md), then run `docker compose up -d --build backend frontend`.
4. Open the [console](http://localhost:3000), [API docs](http://localhost:8000/docs) or [health endpoint](http://localhost:8000/api/v1/health).

The stack uses Next.js, React, FastAPI, LangGraph, PostgreSQL with pgvector, Redis and Celery. [Explore the architecture](docs/ARCHITECTURE.md).

Stop it with `docker compose down`. Adding `-v` deletes persisted databases and Home Assistant configuration.

</details>

## Benchmarks

![Local Qwen 3.5 4B median and 95th percentile response times. Text 266 and 391 ms. Vision 578 and 797 ms.](docs/assets/ollama-latency.svg)

These are [recorded Studio bridge measurements](docs/voice-1.1/VALIDACAO.md#medições) on Windows with Ollama and a **loaded** model. The first request took **6.7 seconds for text** and **22.1 seconds for vision** with the model out of memory. Speech, internet transit and RTSP capture are outside these timings. The synthetic scene does not measure real-world detection accuracy.

## Project status

| Tested | What the tests covered |
| --- | --- |
| **Studio** | Docker image, synthetic scenes, upgrades and rollback. One physical USB webcam was tried with four local models. |
| **Platform** | Chrome at 390 and 1280 pixels, temporary PostgreSQL, two simulated homes and simulated Frigate and Home Assistant data. |
| **Voice** | Home Assistant Core without audio. The relay was exercised with a simulated Alexa and a real local model. |
| **Face recognition** | Real models on a public dataset and a simulated enrollment flow in the browser. |
| **Speaker recognition** | Real model on public Portuguese speech and a simulated enrollment flow in the browser. |

**Physical validation still pending** includes an Echo, RTSP cameras, live household devices and face and voice enrollment with consenting participants. See the [test report and five-minute demo](docs/implementacao/testes.md).

## Security

Keep the Studio panel, camera feeds and Ollama off the public internet. Studio binds its panel and voice bridge to `127.0.0.1` on ports `8787` and `8011`. A voice terminal identifies a device. Anyone in earshot may be able to speak to it. Never use a face, a voice or an AI image description as a security or safety decision.

## Testing

After preparing the [WSL environments](docs/voice-1.1/VALIDACAO.md), run the suites from the repository root.

```bash
bash tests/run_wsl.sh
```

For a run with external networking blocked, use `bash tests/isolated_wsl.sh`. See the [browser test instructions](docs/implementacao/testes.md) for synthetic fixtures and the history demo.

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
| [docs/rostos](docs/rostos/README.md), [docs/vozes](docs/vozes/README.md) | Face and speaker recognition |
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
