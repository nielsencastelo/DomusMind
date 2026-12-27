# Domus: from zero to your first conversation

Domus is an assistant that runs on your computer: it talks, describes what the camera shows and controls lights and plugs.
Allow about 20 minutes, mostly downloads.

## What you need

- A computer with at least 8 GB of memory and an internet connection for the initial downloads.
- Chrome or Edge, a microphone for voice chat and an optional webcam.
- Docker and one AI provider. Choose Gemini or Ollama in [step 2](#2-choose-the-ai).

## Installation by operating system

Follow the instructions for your computer, then continue to [step 1](#1-start). The launcher sets up PostgreSQL and the Studio dependencies for you.

### Windows

Install [Docker Desktop for Windows](https://docs.docker.com/desktop/setup/install/windows-install/), start it and use Linux containers. For the simplest installation, [download the ZIP](https://github.com/nielsencastelo/DomusMind/archive/refs/heads/main.zip) and extract it. Open the folder containing `INICIAR.bat`.

### Linux

Install [Docker Engine for your distribution](https://docs.docker.com/engine/install/) and the [Docker Compose plugin](https://docs.docker.com/compose/install/linux/). You also need Bash, curl and Git. On Ubuntu or Debian, install those three tools with the following commands.

```bash
sudo apt update
sudo apt install bash curl git
```

Run `docker info` and `docker compose version` as the user who will start Studio. Both commands should succeed. If Docker reports a permissions error, review the [Linux post-installation steps](https://docs.docker.com/engine/install/linux-postinstall/).

### macOS (experimental)

Install [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/). Choose the download for your processor under **Apple menu → About This Mac**. Start Docker Desktop and wait for the engine to become ready.

Open Terminal and run `git --version`. If macOS prompts you to install the Command Line Tools, accept and wait for installation to finish. Check that `docker info` and `docker compose version` both succeed.

The steps below use the same Bash launcher as Linux. **A full installation on Apple silicon or Intel Macs has yet to be verified.**

## 1. Start

**Windows** users can double-click `INICIAR.bat` in the extracted folder. The launcher opens Studio and signs you in.

**Linux and macOS** users can run the following commands in Terminal. If you already downloaded the ZIP, open the extracted folder in Terminal and run only the last command.

```bash
git clone https://github.com/nielsencastelo/DomusMind.git
cd DomusMind
bash iniciar.sh
```

The first run creates `studio/.env`, builds the Docker image, downloads recognition models and starts the database and dashboard. Wait for the launcher to print the address, then open [Studio](http://localhost:8787).

If prompted, open `studio/.env` in a text editor and copy only the value after `ADMIN_TOKEN=`. Keep this file private. It also holds the key that unlocks your settings.

The language selector is at the top right. It applies to the screens, the answers and the voice.

## 2. Choose the AI

**Gemini.** Create a key in [Google AI Studio](https://aistudio.google.com/apikey), paste it into the notice on **Home** and click **Test and use**. Enable the photo option if you want Gemini to analyze camera images. Google's quotas and pricing apply.

**Ollama.** Install and start [Ollama](https://ollama.com/download) on the computer running Docker. Download a vision model in a terminal with `ollama pull qwen3.5:4b`. Select it in Studio and run **Vision → Compare providers → Test Ollama**. You can try text and images before setting up voice.

For offline voice chat, run `.\INICIAR.bat -Local` in PowerShell on Windows or `bash iniciar.sh --local` on Linux or macOS from the project folder. The initial download requires internet access and adds about 850 MB. Then select **Assistant → Where Domus thinks → Everything on this computer, no internet**. See [local AI setup](../ia/README.md).

## 3. Talk

Click **Talk by voice**, allow the microphone and camera, and wait for "Listening". Try:

- "What can you see?"
- "Why is the sky blue?"
- "End conversation"

## 4. Lights and plugs (optional)

1. From the project folder, run `.\INICIAR.bat -Casa` in PowerShell on Windows or `bash iniciar.sh --casa` on Linux or macOS. This starts Home Assistant alongside Studio. If you also want offline voice, run the voice setup command separately first.
2. At <http://localhost:8123>, create an account. It stays on your computer.
3. **Settings → Devices & services → Add integration**. Pick the brand. For Sonoff, sign in with your eWeLink app account. Test the
   device there first.
4. Click your name → **Security → Long-lived access tokens → Create token**. Copy it. The tokens in `studio/.env` do not work here.
5. In Domus, under **Automation**, paste the token and save. Click **Find in Home Assistant**, choose the device, give it a short
   name and a room, such as `Light` and `Office`, and authorise it.
6. In **Assistant**, tick **Allow turning authorised devices on and off** and save.

Say "Turn on the office light", then "Now turn it off".

## 5. Alexa (optional, advanced)

Requires your own website or server, and the skill is in Brazilian Portuguese only. See the [Alexa guide](../alexa/README.md).

## Common problems

| Symptom | What to do |
|---|---|
| Docker is unavailable | Start Docker Desktop or Docker Engine. Check `docker info` and `docker compose version`, then restart Studio. |
| Studio does not open | From the project folder, run `docker compose -f studio/compose.yaml ps` and `docker compose -f studio/compose.yaml logs --tail 50 studio db`. Check whether ports 8787, 8011 or 5433 are already in use. |
| Ollama works in Terminal but Studio cannot reach it | Check `ollama list` on the host and `OLLAMA_URL` in `studio/.env`. Studio defaults to `http://host.docker.internal:11434`. On Linux, Docker Engine may be unable to reach a service listening only on the host's loopback address. See [Ollama networking](https://docs.ollama.com/faq#how-can-i-expose-ollama-on-my-network). |
| "Google refused this key" | copy the whole key, without spaces |
| "returned 429" | the key's quota is used up for now |
| Stuck on "Listening" | pick another microphone and check the browser permission |
| "Home Assistant refused the token" | create the token in Home Assistant, item 4 above |
| Anything else | **Diagnostics → Check now** |

## Good to know

- With Gemini, your questions, audio and requested photos go to Google. Domus does not write photos or audio to disk.
- Each person should use their own key and computer. Do not publish the panel on the internet or share `studio/.env`.
- AI makes mistakes. Do not use it for security, health or devices that must not be switched by accident.

## Stop, restart and update

Run these commands from the project folder.

- Stop Studio and PostgreSQL with `docker compose -f studio/compose.yaml stop`. If you started the bundled Home Assistant, stop it separately with `docker compose -f studio/casa/compose.yaml stop`.
- If you started Studio with `RODAR-WSL.ps1`, stop it with `.\RODAR-WSL.ps1 -Parar` in PowerShell. PostgreSQL keeps running in Docker; the command above stops it too.
- Restart with the same launcher you used in [step 1](#1-start). Use the Home Assistant option again if needed.
- Before updating, [back up the database](../studio/banco.md) and keep `studio/.env`. For a Git installation, run `git pull --ff-only`. For a ZIP installation, extract the new release into a separate folder and copy your existing `studio/.env` into its `studio` folder. Run the launcher again to rebuild Studio.
