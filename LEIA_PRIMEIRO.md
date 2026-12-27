# DomusMind Studio 1.1 · Precision 5860

**New installation?** Follow the [Windows, Linux and macOS setup guide](docs/guia/en.md#installation-by-operating-system). The instructions below describe the original Windows and WSL setup for Studio 1.1.

Test version for Windows 11, Docker Desktop with WSL2, and Ollama. Base checked against [nielsencastelo/DomusMind · 5a41bbc](https://github.com/nielsencastelo/DomusMind/tree/5a41bbc36d0b1f179afce23fc12ea558ec5d2033). The ZIP contains the complete base project with the new module. It does not include keys, personal credentials, a database, model weights, or firmware.

## What do you want to do?

| Situation | Go to |
|---|---|
| I have never used it | [User guide](docs/guia/en.md) · [Português](docs/guia/pt-BR.md) · [Español](docs/guia/es.md) |
| Installation with full details | [First test in five steps](#first-test-in-five-steps) |
| I already use 1.0 | [Upgrade from 1.0](#upgrade-from-10) |
| Go back to 1.0 | [Rollback](docs/voice-1.1/ROLLBACK.md) |
| Home Assistant and satellites | [Home Assistant installation](docs/voice-1.1/INSTALACAO_HA.md) |
| Talk by voice in the dashboard, with Gemini | [Conversation and demo script](docs/studio/conversa.md) |
| Turn on lights and smart plugs, including Sonoff | [Devices](docs/studio/aparelhos.md) |
| Set up and use Alexa | [Alexa guide](docs/alexa/README.md), or the Help screen in the dashboard |
| Alexa through AWS Lambda, and Sonoff | [Alexa](docs/voice-1.1/ALEXA.md) |
| What has been tested and what is missing | [Validation](docs/voice-1.1/VALIDACAO.md) |

| Port | Use | Default access |
|---|---|---|
| 8787 | dashboard | this machine only |
| 8011 | voice bridge, text only | this machine only |
| 11434 | Ollama, on Windows | already existing |
| 8123 | Home Assistant, optional | already existing |

![Studio 1.1 with a simulated camera](studio/painel.png)

## First test in five steps

1. Extract the ZIP into a new folder. Open Docker Desktop in Linux containers mode. You do not need to enable the GPU in the Studio container. Ollama runs on the host, where it uses the GPU when available.
2. On Windows, double-click `INICIAR.bat`, or run `./INICIAR.ps1` in PowerShell. The dashboard opens already authenticated. On WSL, run `bash iniciar.sh`. Choose only one method. If the PowerShell policy blocks the script, run the manual commands below. If the previous prototype is listening on port 8011, stop only that service before starting the new one.
3. Open [localhost:8787](http://localhost:8787). In a local editor, open studio/.env and copy only the ADMIN_TOKEN value for the login. Do not send the file or photos of it. Each visit requires a new login. The browser keeps the token in memory.
4. If the initial model, `gemma3:4b`, is not installed, Home shows the installed models that accept images. Choose one and click Use this model. To change it later, use Assistant. In Home, try a general question first. For the camera, start with the USB webcam.
5. After validating the dashboard, follow [Voice and automation](studio/VOZ.md) for the Echo and the Sonoff devices. You do not need to modify or reset the Echo.

### Manual commands in PowerShell

Run them from the folder that contains this guide.

```powershell
Set-Location studio
py -3 setup_studio.py
docker compose up -d --build
docker compose ps
Invoke-RestMethod http://localhost:8787/health
```

On WSL, use python3 instead of py -3 and curl -fsS for health. If the host has no Python, generate the .env from studio in PowerShell with `docker run --rm -v "${PWD}:/work" -w /work python:3.11-slim python setup_studio.py`. Then run Compose from the studio folder. Do not run docker compose from the root for this test. The main project has more services, requires its own configuration, and may run migrations.

### Upgrade from 1.0

1. Keep a copy of `studio/.env` and of the volume, as described in [ROLLBACK.md](docs/voice-1.1/ROLLBACK.md#before-updating).
2. Extract 1.1 into a new folder. Copy `studio/.env` from 1.0 to the new `studio` folder. Do not generate another one.
3. In the new `studio` folder, run `docker compose up -d --build`. The volume is the same as in 1.0.
4. Sign in with the same `ADMIN_TOKEN`. Keys, camera, and permissions are kept. The previous configuration stays in `settings.v1.bak`.
5. Register the Echo in Terminals. Before registration, the skill only offers local questions. Link a camera and authorize vision per terminal. The old `.env` has no `ASSIST_TOKEN`; it is optional.

If the service does not start and the log mentions `STORAGE_KEY`, the `.env` is not the original one. Nothing was changed: restore the correct file.

### If you already have the DomusMind repository, without Studio

Back up the settings, PostgreSQL, and volumes. Confirm the Git state. Use a dedicated branch. Example on WSL, changing the package path.

```bash
git status --short
git switch -c feature/domusmind-studio
PACOTE=/caminho/extraido/DomusMind
test ! -e studio && cp -R "$PACOTE/studio" ./
cp -n "$PACOTE"/{INICIAR.ps1,iniciar.sh,LEIA_PRIMEIRO.md} .
git check-ignore studio/.env
bash iniciar.sh
```

Copy from a clean extraction, before generating credentials. If studio already exists, review the differences and preserve the .env and the storage key. Do not merge blindly. The localhost address assumes that the browser is on the Precision. Studio works without this link.

## AI configuration

- **Local Ollama**. In Assistant, use List Ollama and choose an installed model; the list indicates which ones accept images. Text and vision can use different models. The default is `gemma3:4b`; if you want to use it, first run `ollama pull gemma3:4b`. The measurements for this machine are in [VALIDACAO.md](docs/voice-1.1/VALIDACAO.md#measurements). Studio does not download models automatically. Avoid models marked as cloud if you want local data. Confirm actual GPU use with ollama ps and nvidia-smi. Start without running YOLO, Whisper, XTTS, and other LLMs at the same time.
- **Gemini**. Create or reuse an [API key](https://aistudio.google.com/apikey) without sharing it. Paste it in Assistant → Gemini API key. Save before clicking List Gemini. Select the identifier of an active model that accepts text and images. The initial value is only an example and may be discontinued. The list returns up to 100 generateContent models and does not prove visual support. First change Text to Gemini. Ask “What is the capital of Rio Grande do Norte?”. If you want to analyze a photo in the cloud, select Gemini in Vision and tick the image permission. Save. Costs and quotas depend on the account.
- **Recommended hybrid**. Text on Gemini, Vision on Ollama. There is no automatic retry with another provider when an error occurs. Strict local mode restricts Studio's HTTP destinations and refuses remote models identified by Ollama. To guarantee isolation, also control the outbound network access of the local services. The Alexa skill and browser dictation still use the network. The key, credentials, and configuration are encrypted in the studio_data volume. STORAGE_KEY is in studio/.env. Keep separate backups. The host administrator can access both. Do not remove the .env to solve failures. Empty secret fields keep their value. Type __DELETE__ to delete a secret.
- **Style**. Set the personality to “You are Domus, my home assistant. Answer in Portuguese, mention only what you can observe, and ask for confirmation when context is missing.” Memory keeps up to four exchanges per conversation, in RAM; the number is adjustable. Photos do not go into this memory. Saving the configuration, restarting, or clearing removes this context. Voice results have their own expiration. People who share an Echo also share that context.

## Test the two cameras

### EMEET USB

Use Chrome or Edge on the workstation's own Windows, on localhost. In Home → Webcam · USB, turn on the webcam, grant access, and select the EMEET. Close Teams or Zoom if the device is busy. The preview stays in the browser. Capture a frame, check the image, and click Describe scene or Anyone there?. Ask questions about the frame. To refresh it, turn on the webcam and capture again. The image only goes to the bridge when you request analysis. The webcam used is the one on the computer that opened the page. It does not require USB in WSL or a driver in the container. Close image removes the displayed frame and stops the preview.

### Hikvision IP

The photo identifies the brand. The exact IP, channel, and model must be checked on the router, the NVR, or the device's own control panel. The IP 192.168.2.218 in the repository is an example value, not confirmation of the current IP.

1. Reserve the private IP through DHCP, create a view-only user, and confirm RTSP on the device. Start with H.264 on the substream. Keep the device off the internet.
2. Validate with VLC → Open Network Stream. Implemented pattern for channel 1 — rtsp://IP:554/Streaming/Channels/102 for secondary, 101 for main. The actual path depends on the model. Use the authentication dialog. If the device uses another path, enter it in Vision → RTSP path.
3. In Vision, fill in only the IP without a protocol, the RTSP port, channel, stream, user, and password. Save and close. Capture a frame. The program reads one image per request and releases the connection. A failed capture does not query another camera.
4. Physically check the room before enabling voice. Ask “Is there a chair visible? On which side?”. Change something in the room, capture again, and compare. To avoid confusion, the time next to the photo indicates when the browser received the frame. It is not the camera's internal clock.
5. A skill query makes a new RTSP capture. It uses neither the EMEET nor the previous browser frame. Each terminal only queries the cameras ticked for it in Terminals. If the room mentioned has no camera, Domus says so and does not use another one. Do not use AI analysis as a security guarantee or to open the gate.

## Integrations and limits

- **Home Assistant**. In Automation, configure the token and the exact entity, such as switch.luz_escritorio. The HA state button queries only that entity. Turning things on and off by voice is disabled by default and requires general, terminal, and entity permission. Keep the Sonoff devices on their original Alexa path.
- **Dictation and reading aloud**. The Dictate button uses the recognition available in the browser and asks for confirmation, because it may send audio to the vendor. There is no permanent listening. Reading aloud uses the browser's speech synthesis. Do not confuse this with the Whisper and XTTS services of the original backend.
- **Network**. Ports 8787 and 8011 are mapped to loopback. If Gemini works and Ollama does not, check whether Ollama accepts traffic from the Docker network and review OLLAMA_URL in studio/.env. DOMUS_URL and HA_URL are also configurable. Use an internal route and a firewall. Avoid exposing Ollama, RTSP, Home Assistant, the dashboard, or the backend to the internet. The default installation assumes Docker Desktop. If you change URLs, run docker compose up -d --force-recreate in the studio folder.
- **Diagnostics**. Start with the Diagnostics screen, which shows the fix for each failure. In studio, run docker compose ps and docker compose logs --tail 60 studio. If an image fails, check the port, channel, video credential, resolution, and connectivity from the container. Before sharing logs, remove URLs, passwords, and keys.
- **Tests**. In studio, run `docker compose run --rm studio python -B test_studio.py`, or install requirements.txt in an isolated Python 3.11/3.12 environment and run python -B test_studio.py. The tests replace external services and use a temporary folder. They do not use the physical camera. The full suite runs on WSL with `bash tests/run_wsl.sh`; see how to create the environments in [VALIDACAO.md](docs/voice-1.1/VALIDACAO.md#test-environments).
- **Rollback**. To go back to 1.0, follow [ROLLBACK.md](docs/voice-1.1/ROLLBACK.md). To shut down, run docker compose down without -v in studio. Preserve studio/.env and the volume. Remove the optional frontend link. If you enabled an external integration, revoke the credentials and disable the tunnel and the skill trigger.

### References

[DomusMind](https://github.com/nielsencastelo/DomusMind) · [Gemini vision](https://ai.google.dev/gemini-api/docs/image-understanding) · [Ollama vision](https://docs.ollama.com/capabilities/vision) · [Webcam](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia) · [Echo Dot Assist](https://github.com/Gamer92000/echo-dot-assist).
