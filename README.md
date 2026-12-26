<div align="center">

<img src="docs/assets/domusmind-home.png" width="100%" alt="DomusMind — a connected home at dusk, with a lit office and a cat in the yard">

# Ask your home what happened.

**Get a greeting by name, ask what’s on camera and turn on the office light.**<br>
DomusMind brings local AI, cameras and Home Assistant together on your computer.

[**Try Studio**](#quick-start) · [**The AI team**](#the-ai-team-behind-your-home) · [**Face and voice recognition**](#face-and-voice-recognition) · [**Voice**](#voice) · [**Explore Platform**](#platform) · [**Documentation**](#documentation)

[English](docs/guia/en.md) · [Português do Brasil](docs/guia/pt-BR.md) · [Español](docs/guia/es.md)

</div>

> **“What happened in the yard in the last two hours?”**<br>
> A cat appeared at 1:15 pm. The camera records cover only part of those two hours, so there may have been other events.

![Simulated timeline from noon to 2 pm. Coverage runs from 1 to 1:30 pm, with a cat detected at 1:15 pm.](docs/assets/yard-timeline.svg)

That’s a [reproducible Platform demo](docs/implementacao/testes.md) with two simulated homes. Open the evidence to see the time, camera and source. The second home’s event stays out of the answer. With your own setup, [Frigate](docs/eventos/README.md) supplies the detections.

| Start with | What you can do | What you need |
| --- | --- | --- |
| **[Studio 1.1](#quick-start)** | Get a personal greeting, ask about a snapshot, talk to Domus or control approved lights and plugs. | Docker and a local model or Gemini. Try the built-in scene without a camera. |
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

**Ready for a real scene?** In **Home**, select your webcam, capture a frame and ask *“What’s on my desk?”* You can ask another question about the same image or capture a new one to see what changed. Studio also supports Hikvision and other RTSP cameras.

<details>
<summary><strong>See the Studio panel with the simulated camera</strong></summary>

![Studio in Portuguese, showing a simulated tabletop camera, the local vision model and chat controls](studio/painel.png)

</details>

<details>
<summary><strong>Connect the office light through Home Assistant</strong></summary>

Open **Automation** in Studio and follow the guided setup.

1. **Connect Home Assistant.** Sign in to your existing instance or create the owner account for a new one. To start the bundled instance, run `.\INICIAR.bat -Casa` in PowerShell or `bash iniciar.sh --casa` on Linux. With `RODAR-WSL.ps1`, you can also start it from the panel.
2. **Find the light.** Studio lists devices Home Assistant already knows. If the light is missing, select its brand under **Add devices**. Some integrations open Home Assistant or the vendor’s sign-in page to finish setup.
3. **Review permissions.** Check the room name, select only the devices you want Domus to control and authorize them. Enable switching in **Assistant**. Try *“Turn on the office light.”*

Fixed rules match your request to an approved device. A command written on a sign in a camera image cannot switch a light. See the [setup guide](docs/guia/en.md#4-lights-and-plugs-optional), [discovery requirements](docs/casa/README.md) and [Sonoff instructions](docs/studio/aparelhos.md).

</details>

> [!IMPORTANT]
> Back up `studio/.env` privately. It holds the key that unlocks saved settings. For an existing installation, follow the [upgrade guide](LEIA_PRIMEIRO.md).

## Face and voice recognition

Open **Home → Domus, it's me! → Face and voice records**. Each person can enroll a face, a voice or both. Ask them to enter their own name and confirm consent before capturing samples. Both features are optional and run on the Studio computer.

| Feature | Enroll | Try it |
| --- | --- | --- |
| [**Face recognition**](docs/rostos/uso.md) | Choose **Register my face**. Follow the webcam prompts until Studio accepts three to five photos, then save the profile. | Return to **Home**, face the webcam in good light and select **Recognize me now**. You can also capture a frame and ask *“Who am I?”* |
| [**Speaker recognition**](docs/vozes/README.md) · experimental | Choose **Register my voice**, read the three prompts aloud and save the profile. | Choose **Test my voice** under **Assistant → Voices** or **Recognize by voice only** on **Home**. Speak for at least 1.5 seconds so Domus has enough speech to compare. |

**How a greeting works.** With both features enabled and enrolled, **Recognize me now** tries the webcam first. If it finds no match, Domus asks you to say a sentence. **Recognize by voice only** skips the camera. You can also opt into a greeting when you open the panel. This briefly activates the webcam and, if needed, the microphone. After a greeting, Studio waits at least 30 minutes before trying another automatic one in that browser.

**What stays on the computer.** Studio encrypts names, dates and numerical representations of faces and voices in `faces.bin` and `speakers.bin`. It discards the enrollment photos and recordings. You can review or delete profiles in **Vision → Faces** and **Assistant → Voices**. Turning recognition off keeps existing profiles. Anyone with the Studio admin token can manage them.

**What can leave the computer.** Enrollment and matching work locally once the models are installed. Each recognition screen has a separate permission for sharing recognized names with Gemini. Leave both off to keep Domus from adding those names to Gemini requests. A live Gemini conversation still sends your speech, including anything you say aloud, to Google. Camera sharing has its own permission.

> [!IMPORTANT]
> A match can be wrong. It personalizes a greeting and never signs anyone in or grants device permissions. Speaker recognition is available in the Studio panel only. Alexa, Home Assistant Assist and Platform do not identify the speaker.

## Voice

**Prefer to speak?** Choose the route that matches the equipment you have and where you want your audio processed.

| Route | Where it runs | Get started |
| --- | --- | --- |
| **Home Assistant Assist** | Can run locally with local speech recognition, synthesis and model configuration. | [Connect the conversation agent](docs/voice-1.1/INSTALACAO_HA.md) |
| **Studio hands-free conversation** | With Gemini, audio goes to Google. In [local mode](docs/ia/README.md), Whisper and Kokoro keep it on your computer. Camera input is optional. | [Set up voice in the panel](docs/studio/conversa.md) |
| **Studio routines** | Say “keep an eye on the camera and call me if someone leaves”. It combines several cameras, acts on a schedule and can be edited. People are detected on your computer. Not a safety device; not yet tested with real cameras. | [Routines](docs/rotinas/README.md) |
| **Amazon Echo** | The custom Alexa skill uses Amazon’s cloud and requires internet access. The model can run at home. | [Hosted relay](docs/alexa/README.md) or [AWS Lambda](docs/voice-1.1/ALEXA.md) |

The included Alexa skill speaks Brazilian Portuguese. After setup, say **“Alexa, abrir Central Domus.”** The skill runs alongside existing Alexa routines. Open **Help** in Studio for supported phrases and setup checks.

### Try a conversation in Studio

After [configuring Gemini](docs/studio/conversa.md), choose **Home → Talk by voice**. Select the microphone and audio output, then pause after each question. Domus can reply in English, Brazilian Portuguese or Spanish.

- **Follow up on a scene.** With webcam sharing enabled, hold up an object and ask *“What am I holding?”* Then ask *“What color is it?”* Studio uses recent conversation context and can capture a fresh frame for a visual question.
- **Talk without video.** Clear **Show the webcam to Domus while talking** before starting. If you enrolled your voice, try *“Do you recognize my voice?”*
- **Look something up.** Enable internet lookups in **Assistant** to ask Gemini to search Google or open a site. Studio shows available sources below the reply. Searches send the question to Google and may incur charges.

## The AI team behind your home

**One hears you. One sees. One knows your face. One answers. You choose where they think.**

| Meet the team | What it does for you | Local mode | Gemini mode |
| --- | --- | :---: | :---: |
| 🧠 **Qwen 3.5** or **Gemma**, through Ollama | Understands *“make it brighter in here”*, chats and describes what the camera sees | ✅ | optional |
| ✨ **Gemini Flash** | Faster, sharper conversation and vision, plus Google Search | — | ✅ |
| 👂 **Whisper** | Turns your speech into text without the internet | ✅ | — |
| 🗣️ **Kokoro** | Natural voice in Portuguese, English and Spanish, without the internet | ✅ | — |
| 🎙️ **Gemini TTS**, Kore voice | The most natural voice | — | ✅ |
| 🙂 **YuNet + SFace** | Greets you by name when it sees you | ✅ | ✅ |
| 🔊 **CAM++** | Knows who is speaking | ✅ | ✅ |

> **No internet? No problem.** Open **Assistant → Where Domus thinks → Everything on this computer**. Studio blocks its own internet requests, and your Gemini settings come
> back when you switch off local mode. Install the local ears and voice once with `RODAR-WSL.ps1 -Local`, `INICIAR.bat -Local` or `bash iniciar.sh --local`.

Platform adds its own crew: **LangGraph** agents, **YOLO** detection, **faster-whisper**, **XTTS v2** and a choice of Ollama, Gemini, OpenAI or Claude per agent.
[See every model, licence and measured result](docs/ia/README.md).

## AI models in Studio

When you ask *“What am I holding?”* with the webcam enabled, Studio takes a frame for that turn. Gemini transcribes your question, the selected vision model examines the frame and a speech model reads the answer aloud. The panel analyzes individual snapshots, so it can miss changes between questions.

Open **Assistant** to check your text, vision and voice settings. The table lists the [defaults](studio/models.py) and [model selection rules](studio/server.py). Your saved choices can differ.

| Task | Model or service | Where it runs |
| --- | --- | --- |
| Answer text questions | Ollama defaults to `gemma3:4b`. The quick start uses `qwen3.5:4b`. You can also select Gemini Flash. | On your computer with a local Ollama model, or on Google’s servers with Gemini. |
| Describe objects and scenes | A vision-capable Ollama model or Gemini Flash. If you leave the separate Ollama vision model blank, Studio uses the selected text model for images too. | Local with a downloaded vision model. Sending frames to Gemini requires permission. |
| [Locate and recognize faces](studio/faces.py) | YuNet locates faces. SFace compares each face with enrolled profiles. | Local CPU via OpenCV. |
| [Identify the speaker](studio/speakers.py) | CAM++ compares a voice sample with enrolled voices. This feature is experimental. | Local CPU via ONNX Runtime. |
| Transcribe speech during **Talk by voice** | `gemini-3.5-flash-lite` converts microphone audio to text. | Google receives the audio, even when speaker identification runs locally. Local mode uses Whisper on your CPU instead. |
| Read replies aloud | Gemini speech synthesis defaults to `gemini-3.8-flash-lite-tts` with the **Kore** voice. The panel also offers browser read-aloud. | Gemini receives the reply text. Browser processing depends on the installed voice. Local mode uses Kokoro on your CPU instead. |

During initial Gemini setup, Studio checks the models available to your API key. It tries `gemini-3.6-flash`, `gemini-3.5-flash-lite` and `gemini-2.5-flash` in that order for chat and, if you allow photo sharing, vision.

**Can I keep the same voice with a local model?** Yes. Choose local Ollama models for text and vision and keep Gemini as the panel voice. Google still handles transcription and speech synthesis. **Strict local mode** blocks Gemini, so hands-free conversation in the panel becomes unavailable. You can still type questions, analyze snapshots with a local vision model and use [face and speaker recognition](#face-and-voice-recognition).

## Architecture

![Studio connects locally to a browser, Assist, Ollama, IP cameras and Home Assistant. Alexa and optional Gemini use the internet.](docs/assets/domusmind-routes.svg)

With the hosted relay, the agent at home initiates the HTTPS connection. The relay exchanges text with Studio, keeping camera frames off the relay. You can run Studio without either internet route.

- **Local inference** — Ollama handles text and vision. Studio’s strict local mode blocks its own outbound internet requests. Gemini image sharing requires separate permission.
- **Device access** — Assign cameras and permissions to each voice terminal. Revoke a terminal without changing the others.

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
| [Studio conversation](docs/studio/conversa.md) | Microphone, webcam, audio output, languages and internet searches |
| [Home Assistant setup](docs/casa/README.md) | Guided setup, network discovery and supported installation modes |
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
