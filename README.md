<div align="center">

<img src="docs/assets/domusmind-home.png" width="100%" alt="DomusMind — a connected home at dusk, with a lit office and a cat in the yard">

# Ask your home what happened.

**Get a greeting by name, ask what’s on camera and turn on the office light.**<br>
DomusMind brings local AI, cameras and Home Assistant together on your computer.

[**Try Studio**](#quick-start) · [**Camera routines**](#camera-routines-and-reminders) · [**Memory**](#memory-and-history) · [**Recognition**](#face-and-voice-recognition) · [**Voice**](#voice) · [**AI models**](#ai-models-in-studio) · [**Documentation**](#documentation)

[English](docs/guia/en.md) · [Português do Brasil](docs/guia/pt-BR.md) · [Español](docs/guia/es.md)

</div>

> **“What happened in the kitchen last night?”**<br>
> With a camera routine and event history enabled, Domus can use recorded visits and alerts to answer. It can also tell you when the camera wasn’t watching.

Start with a [simulated scene](#quick-start), then connect cameras and lights as you need them. You can [talk to Domus offline](#voice), set reminders and find past conversations by meaning.

## Installation by operating system

Start Docker and follow the [installation guide](docs/guia/en.md#installation-by-operating-system) for your system. The first run creates `studio/.env`, builds Studio and starts PostgreSQL. You can use [Gemini](docs/guia/en.md#2-choose-the-ai) without installing Ollama, or follow the local example below.

| System | Prerequisites | Start from the project folder |
|---|---|---|
| Windows | [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) with Linux containers | Double-click `INICIAR.bat` |
| Linux | [Docker Engine](https://docs.docker.com/engine/install/) with the Compose plugin, Bash and curl | `bash iniciar.sh` |
| macOS (experimental) | [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/) for Apple silicon or Intel | `bash iniciar.sh` in Terminal |

**To stop Studio**, see [Stop, restart and update](docs/guia/en.md#stop-restart-and-update).

**macOS compatibility is unverified.** The instructions use the existing Bash launcher. A complete installation has yet to be validated on either Mac architecture.

## Quick start

Try a local vision model with a drawing of a box on a table. You can run this first test without a cloud key, a physical camera or a Home Assistant installation.

1. Start Docker for [your operating system](#installation-by-operating-system). Install [Ollama](https://ollama.com/download) and start it on the same computer.
2. Download a vision model and clone the project with Git. If you already have the project, run only the first command and open the project folder.

   ```bash
   ollama pull qwen3.5:4b
   git clone https://github.com/nielsencastelo/DomusMind.git
   cd DomusMind
   ```

3. On **Windows**, double-click `INICIAR.bat`. On **Linux**, **WSL** or **macOS** (experimental), run `bash iniciar.sh`.
4. Open [Studio on localhost](http://localhost:8787). If prompted, use the `ADMIN_TOKEN` from `studio/.env`. Select your language and choose the downloaded model for vision.
5. Go to **Vision → Compare providers → Test Ollama**. Studio sends a drawing to the local model and asks whether there’s a box on the table. Check the answer against the picture.

**Ready for a real scene?** In **Home**, select your webcam, capture a frame and ask *“What’s on my desk?”* You can ask another question about the same image or capture a new one to see what changed. Studio supports RTSP cameras. We tested Studio with a USB webcam, a Hikvision camera and a Yoosee camera.

<details>
<summary><strong>See the Studio panel with the simulated camera</strong></summary>

![Studio in Portuguese, showing a simulated tabletop camera, the local vision model and chat controls](studio/painel.png)

</details>

<details>
<summary><strong>Connect the office light through Home Assistant</strong></summary>

Open **Automation** in Studio and follow the guided setup.

1. **Connect Home Assistant.** Sign in to your existing instance or create the owner account for a new one. To start the bundled instance, run `.\INICIAR.bat -Casa` in PowerShell or `bash iniciar.sh --casa` on Linux or macOS (experimental). With `RODAR-WSL.ps1`, you can also start it from the panel.
2. **Find the light.** Studio lists devices Home Assistant already knows. If the light is missing, select its brand under **Add devices**. Some integrations open Home Assistant or the vendor’s sign-in page to finish setup.
3. **Review permissions.** Check the room name, select only the devices you want Domus to control and authorize them. Enable switching in **Assistant**. Try *“Turn on the office light.”*

Fixed rules match your request to an approved device. A command written on a sign in a camera image cannot switch a light. See the [setup guide](docs/guia/en.md#4-lights-and-plugs-optional), [discovery requirements](docs/casa/README.md) and [Sonoff instructions](docs/studio/aparelhos.md).

</details>

> [!IMPORTANT]
> Back up `studio/.env` privately. It holds the key that unlocks saved settings. For an existing installation, follow the [upgrade guide](LEIA_PRIMEIRO.md).

## Camera routines and reminders

![Three rooms connected to one home computer. An older man walks through the living room, a woman speaks into a kitchen microphone and a father plays with his child under a playroom camera.](docs/assets/domusmind-multiroom.png)

*One home, several viewpoints. Cameras help Domus follow movement between rooms. During a voice conversation, a room’s microphone helps Domus understand what you mean by “here.”*

Open **Routines** or ask Domus directly. A direct request can save and start a routine immediately. Review the list in the conversation to check what was saved, then edit, pause or delete it.

| Try saying | What happens |
| --- | --- |
| “Turn off the office light every night at ten.” | Studio schedules an action for an authorized Home Assistant device. Follow up with “Change it to eleven.” |
| “Remind me to water the plants tomorrow at eight in the morning.” | Domus announces a one-time reminder. |
| “Let me know if someone appears in the kitchen between 10 pm and 6 am.” | Studio checks the selected camera for people during that time window. |
| “Tell me if you see me without glasses.” | The vision model checks the scene every 15 seconds by default. Say “Check every 30 seconds” to change the interval. |

**Use several cameras.** In **Routines → Cameras on this computer → Show cameras**, select and name up to four USB cameras. [IP cameras](docs/studio/cameras.md) registered in **Vision** are also available. Keep the panel tab open for USB cameras. IP camera routines can run while the tab is closed as long as Studio is running.

A departure routine combines observations across its cameras so moving from the living room to the kitchen needn’t trigger an alert. Ask *“What’s in the living room?”* to use a recent frame from that camera. For a person-specific routine, enroll their face with consent and check whom the saved routine covers. If no profile matches, the routine may apply to **anyone**.

**Alerts and privacy.** Studio can alert you on screen, aloud or through the Home Assistant mobile app. People detection runs locally. A scene check such as the glasses example sends an image to the selected vision model at each check. With Gemini, that uses Google’s API quota. Use local vision to keep those frames on your computer.

### Family check-ins

Agree on which shared spaces to monitor with the people who use them. Try each [routine](docs/rotinas/README.md) together and check where the alert arrives.

- **An older parent.** *“Let me know if Dad leaves the cameras’ view.”* With Dad’s consent, enroll his face and select the living room and kitchen cameras. Moving between them can keep him in view. An alert means the cameras lost sight of him. He may still be at home.
- **A child at play.** *“Let me know if someone appears in the hallway during playtime.”* Choose the hallway camera and set the playtime hours in **Routines**. This alerts you to anyone entering the frame, including adults. It requires no face profile for the child.

> [!WARNING]
> Cameras can miss events and alerts can arrive late. Keep an adult directly supervising children and maintain any care an older person needs. A quiet panel gives no assurance that everyone is safe.

## Memory and history

Try *“Remember that I prefer dim lights at night.”* In a later conversation, ask *“How do I like the lights in the evening?”* Studio can recall preferences and find related conversations even when you use different words.

- **Manage what Domus remembers.** In **Memory**, review, correct or delete facts. Recognized people can have personal memories. Without a match, memories are shared with the household. Anyone with panel access can review all records.
- **Search the conversation log.** Under **Memory → Conversation history**, filter by word or date, export a CSV or delete the history. Deleting a remembered fact leaves the separate log intact. The exported CSV is unencrypted.
- **Control retention.** Records are kept indefinitely by default. Choose 30 days, 90 days or one year. Turning off a category deletes its records. Say *“Don’t save this conversation”* to stop recording the current exchange and remove its content from history.

[Studio memory](docs/lembrar/README.md) uses PostgreSQL with pgvector. Text is encrypted with the storage key. Dates, record types and search vectors remain readable in the database. Memory stores no audio or pictures. With Gemini, relevant memories and excerpts can accompany your question. The full audit log stays out of model prompts.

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
> A match can be wrong. It personalizes a greeting and never signs anyone in or grants device permissions. Speaker recognition is available in the Studio panel only. Alexa and Home Assistant Assist do not identify the speaker.

## Voice

**Prefer to speak?** Choose the route that matches the equipment you have and where you want your audio processed.

| Route | Where it runs | Get started |
| --- | --- | --- |
| **Home Assistant Assist** | Can run locally with local speech recognition, synthesis and model configuration. | [Connect the conversation agent](docs/voice-1.1/INSTALACAO_HA.md) |
| **Studio hands-free conversation** | With Gemini, audio goes to Google. In [local mode](docs/ia/README.md), Whisper and Kokoro keep it on your computer. Camera input is optional. | [Set up voice in the panel](docs/studio/conversa.md) |
| **Amazon Echo** | The custom Alexa skill uses Amazon’s cloud and requires internet access. The model can run at home. | [Hosted relay](docs/alexa/README.md) or [AWS Lambda](docs/voice-1.1/ALEXA.md) |

The included Alexa skill speaks Brazilian Portuguese. After setup, say **“Alexa, abrir Central Domus.”** The skill runs alongside existing Alexa routines. Open **Help** in Studio for supported phrases and setup checks.

### Try a conversation in Studio

Choose [Gemini](docs/studio/conversa.md) or [install local voice support](docs/ia/README.md), then select **Home → Talk by voice**. Select the microphone and audio output, then pause after each question. Domus can reply in English, Brazilian Portuguese or Spanish.

- **Use microphones in different rooms.** In **Home → Home microphones**, select the microphones and label each room. Studio compares speech against background noise and uses the clearest recording. When you say *“Turn on the light here,”* the selected microphone’s room helps Domus interpret *“here.”*
- **Interrupt a reply.** Ask a follow-up while Domus is answering. To silence the reply without ending the conversation, say *“Stop talking”* or press **Esc**. Voice controls stay available when you change sections.
- **Follow up on a scene.** With webcam sharing enabled, hold up an object and ask *“What am I holding?”* Then ask *“What color is it?”* Studio uses recent conversation context and can capture a fresh frame for a visual question.
- **Talk without video.** Clear **Show the webcam to Domus while talking** before starting. If you enrolled your voice, try *“Do you recognize my voice?”*
- **Look something up.** Enable internet lookups in **Assistant** to ask Gemini to search Google or open a site. Studio shows available sources below the reply. Searches send the question to Google and may incur charges.

### Talk offline

Install Ollama and a vision model as described in [Quick start](#quick-start). While online, run `.\RODAR-WSL.ps1 -Local` in PowerShell for WSL, `.\INICIAR.bat -Local` for Docker on Windows, or `bash iniciar.sh --local` on Linux or macOS (experimental). The initial voice download is about 850 MB.

Select **Assistant → Where Domus thinks → Everything on this computer, no internet**. Whisper transcribes speech and Kokoro reads replies in Portuguese, English or Spanish. If the voice models are missing, text, local vision and device controls remain available. Switching back restores your previous Gemini settings. [Local setup and measurements](docs/ia/README.md).

## AI models in Studio

When you ask *“What am I holding?”* with the webcam enabled, Studio takes a frame for that turn. Whisper or Gemini transcribes your question, the selected vision model examines the frame and a speech model reads the answer aloud. The panel analyzes individual snapshots, so it can miss changes between questions.

Open **Assistant** to check your text, vision and voice settings. The table lists the [defaults](studio/models.py) and [model selection rules](studio/server.py). Your saved choices can differ.

| Task | Model or service | Where it runs |
| --- | --- | --- |
| Answer text questions | Ollama defaults to `gemma3:4b`. The quick start uses `qwen3.5:4b`. You can also select Gemini Flash. | On your computer with a local Ollama model, or on Google’s servers with Gemini. |
| Describe objects and scenes | A vision-capable Ollama model or Gemini Flash. If you leave the separate Ollama vision model blank, Studio uses the selected text model for images too. | Local with a downloaded vision model. Sending frames to Gemini requires permission. |
| [Detect people in camera routines](studio/people.py) | YOLOX-S detects people without needing a face profile. | Local CPU. |
| [Find related conversations](studio/meaning.py) | Multilingual MiniLM converts text into vectors for similarity search. | Local CPU with PostgreSQL and pgvector. |
| [Locate and recognize faces](studio/faces.py) | YuNet locates faces. SFace compares each face with enrolled profiles. | Local CPU via OpenCV. |
| [Identify the speaker](studio/speakers.py) | CAM++ compares a voice sample with enrolled voices. This feature is experimental. | Local CPU via ONNX Runtime. |
| Transcribe speech during **Talk by voice** | [Whisper small](studio/local_voice.py) or `gemini-transcribe-1` converts microphone audio to text. `gemini-3.5-flash-lite` steps in when you talk over Domus or the main model is unavailable. | Whisper runs on your CPU. With Gemini, Google receives the audio and names of configured cameras, rooms and devices to help with spelling. |
| Read replies aloud | Gemini speech synthesis defaults to `gemini-3.8-flash-lite-tts` with the **Kore** voice. The panel also offers browser read-aloud. | Gemini receives the reply text. Browser processing depends on the installed voice. Local mode uses Kokoro on your CPU instead. |

During initial Gemini setup, Studio checks the models available to your API key. It tries `gemini-3.6-flash`, `gemini-3.5-flash-lite` and `gemini-2.5-flash` in that order for chat and, if you allow photo sharing, vision.

**Can I keep the same voice with a local model?** Yes. Choose local Ollama models for text and vision and keep Gemini as the panel voice. Google still handles transcription and speech synthesis. For offline conversations, [install Whisper and Kokoro](#talk-offline) and switch to local mode.

**Track Gemini usage.** Open **Diagnostics → Gemini usage** to compare today’s and this month’s calls and tokens for text, images, device requests, transcription and spoken replies. Google searches are counted separately. These figures cover traffic through Studio. Your provider determines the price.

## Architecture

![Studio connects locally to the browser, IP cameras, Ollama and one Home Assistant instance for voice requests and device control. Alexa and Gemini are optional internet connections.](docs/assets/domusmind-routes.svg)

**One Home Assistant instance handles both roles.** Assist forwards voice requests to Studio. Studio sends commands back to Home Assistant to control the devices you’ve authorized.

With the hosted relay, the agent at home initiates the HTTPS connection. The relay exchanges text with Studio, keeping camera frames off the relay. You can run Studio without either internet route.

- **Local inference** — Ollama handles text and vision. Studio’s strict local mode blocks its own outbound internet requests. Gemini image sharing requires separate permission.
- **Device access** — Assign cameras and permissions to each voice terminal. Revoke a terminal without changing the others.

## Benchmarks

![Local Qwen 3.5 4B median and 95th percentile response times. Text 266 and 391 ms. Vision 578 and 797 ms.](docs/assets/ollama-latency.svg)

These are [recorded Studio bridge measurements](docs/voice-1.1/VALIDACAO.md#measurements) on Windows with Ollama and a **loaded** model. The first request took **6.7 seconds for text** and **22.1 seconds for vision** with the model out of memory. Speech, internet transit and RTSP capture are outside these timings. The synthetic scene does not measure real-world detection accuracy.

## Project status

| Tested | What the tests covered |
| --- | --- |
| **Studio** | Synthetic scenes, upgrades and rollback. The Docker image was last tested before version 1.5.0. |
| **Cameras** | A USB webcam, a Hikvision camera and two Yoosee cameras, live. The webcam was tested with four local models. |
| **Voice** | Home Assistant Core without audio. The relay was exercised with a simulated Alexa and a real local model. |
| **Face recognition** | Real models on a public dataset and a simulated enrollment flow in the browser. |
| **Speaker recognition** | Real model on public Portuguese speech and a simulated enrollment flow in the browser. |
| [**Routines**](docs/rotinas/README.md) | Simulated camera events, two virtual webcams in Chrome and routine requests with Gemini. |
| [**Memory**](docs/lembrar/README.md) | PostgreSQL with pgvector, browser controls and recall across conversations. |
| [**Settings**](docs/studio/banco.md) | Registrations in PostgreSQL, initial settings from `.env` and the guided first use. |

**Physical validation still pending** includes an Echo, routines with real cameras, phone alerts, live household devices and face and voice enrollment with consenting participants. See the [test report](docs/implementacao/testes.md).

## Security

Keep the Studio panel, camera feeds and Ollama off the public internet. Studio binds its panel and voice bridge to `127.0.0.1` on ports `8787` and `8011`. A voice terminal identifies a device. Anyone in earshot may be able to speak to it. Never use a face, a voice or an AI image description as a security or safety decision.

## Testing

After preparing the [WSL environments](docs/voice-1.1/VALIDACAO.md), run the suites from the repository root.

```bash
bash tests/run_wsl.sh
```

For a run with external networking blocked, use `bash tests/isolated_wsl.sh`. See the [browser test instructions](docs/implementacao/testes.md).

## Repository layout

```text
studio/               Panel, voice bridge, relay agent and Alexa skill files
kinghost/             Django relay for web hosting
custom_components/    Home Assistant conversation agent
tests/                Integration, panel, relay and upgrade tests
docs/                 Guides, invariants and design decisions
```

## Documentation

| Document | Content |
| --- | --- |
| [LEIA_PRIMEIRO.md](LEIA_PRIMEIRO.md) | Installation and upgrade |
| [docs/alexa](docs/alexa/README.md) | Setting up and using Alexa |
| [Camera routines](docs/rotinas/README.md) | Schedules, scene checks, multiple cameras and alerts |
| [Memory](docs/lembrar/README.md) | Search, retention, history export and database backup |
| [AI models](docs/ia/README.md) | Local voice setup, model licenses and benchmarks |
| [Studio conversation](docs/studio/conversa.md) | Microphone, webcam, audio output, languages and internet searches |
| [Home Assistant setup](docs/casa/README.md) | Guided setup, network discovery and supported installation modes |
| [docs/README.md](docs/README.md) | Documentation index |
| [docs/rostos](docs/rostos/README.md), [docs/vozes](docs/vozes/README.md) | Face and speaker recognition |
| [CONTRATO_V2.md](docs/voice-1.1/CONTRATO_V2.md) | Voice bridge API |
| [ROLLBACK.md](docs/voice-1.1/ROLLBACK.md) | Returning to 1.0 |
| [REUSO.md](docs/voice-1.1/REUSO.md) | Third-party reuse and licenses |

## Contributing

Issues and pull requests are welcome. Read the *nao-quebrar.md* file of the module you are changing, run the test suites, and never
include credentials, camera images or household data.

## License

MIT. Developed by Nielsen Castelo Damasceno Dantas and contributors. Test code adapted from
[echo-dot-assist](https://github.com/Gamer92000/echo-dot-assist) keeps its own [MIT notice](tests/compat/echo_dot_assist/LICENSE.echo-dot-assist).
