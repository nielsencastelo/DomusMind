# Domus: from zero to your first conversation

Domus is an assistant that runs on your computer: it talks, describes what the camera shows and controls lights and plugs.
Allow about 20 minutes, mostly downloads.

## What you need

- Windows 10 or 11, or Linux, with at least 8 GB of memory.
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and open. On Linux, Docker Engine with Compose.
- Chrome or Edge, a microphone and, optionally, a webcam.
- A Gemini key from <https://aistudio.google.com/apikey>. Usage follows Google's quota and pricing.

Prefer no cloud? Use [Ollama](https://ollama.com) with a model that understands images, such as `qwen3.5:4b`. For offline voice chat, follow the [local AI setup guide](../ia/README.md).

## 1. Start

1. Download the project and extract it to a folder.
2. On Windows, double-click **INICIAR.bat** ("start"). If Windows says the file is unknown, check that it came from the right source
   and choose **More info → Run anyway**. On Linux: `bash iniciar.sh`.
3. The panel opens already signed in. On Linux, paste the `ADMIN_TOKEN` from `studio/.env`.

The language selector is at the top right. It applies to the screens, the answers and the voice.

## 2. Choose the AI

Paste your Gemini key in the notice on **Home** and click **Test and use**. Tick the photo option if you want it to see the camera.

## 3. Talk

Click **Talk by voice**, allow the microphone and camera, and wait for "Listening". Try:

- "What can you see?"
- "Why is the sky blue?"
- "End conversation"

## 4. Lights and plugs (optional)

1. In PowerShell, in the project folder: `.\INICIAR.bat -Casa`. On Linux: `bash iniciar.sh --casa`. This also starts Home Assistant.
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
| INICIAR mentions Docker | open Docker Desktop, wait until it is ready and run it again |
| "Google refused this key" | copy the whole key, without spaces |
| "returned 429" | the key's quota is used up for now |
| Stuck on "Listening" | pick another microphone and check the browser permission |
| "Home Assistant refused the token" | create the token in Home Assistant, item 4 above |
| Anything else | **Diagnostics → Check now** |

## Good to know

- With Gemini, your questions, audio and requested photos go to Google. Domus does not write photos or audio to disk.
- Each person should use their own key and computer. Do not publish the panel on the internet or share `studio/.env`.
- AI makes mistakes. Do not use it for security, health or devices that must not be switched by accident.
- To stop: in the `studio` folder, `docker compose stop`. When updating, keep `studio/.env`: it unlocks your settings.
