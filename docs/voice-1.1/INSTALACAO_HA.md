# DomusMind in Home Assistant

The component creates a conversation agent for Assist. Home Assistant handles the audio; the Studio receives text.
Tested with Home Assistant **2026.10.4** in a test environment. Other versions were not tested.

## 1. Prepare the Studio

1. Under **Assistant**, tick "Enable the voice bridge" and, if you want, "Allow camera use by voice". Save.
2. Choose the credential in `studio/.env`: `ASSIST_TOKEN`. Installations coming from 1.0 do not have this value. Use
   `VOICE_TOKEN`, or add the line `ASSIST_TOKEN=` with its own value of 32 characters or more, different from the others, and
   recreate the container with `docker compose up -d --force-recreate`.

## 2. Network

| Where Home Assistant runs | Bridge address |
|---|---|
| Container on the same machine | `http://studio:8011`, with the shared network below |
| Another machine | protected private route to port 8011. By default it listens only on `127.0.0.1` |

`localhost` does not work from inside another container. Find the Home Assistant network with `docker network ls`.
In the `studio` folder:

```bash
HA_NETWORK=domusmind_default docker compose -f compose.yaml -f compose.ha.yaml up -d --build
```

```powershell
$env:HA_NETWORK = "domusmind_default"
docker compose -f compose.yaml -f compose.ha.yaml up -d --build
```

Every container on that network can then reach the Studio ports. Use only a trusted network. To undo this, start it
again with `compose.yaml` alone.

## 3. Copy the component

In the project root, with the `homeassistant` service of the main Compose running:

```bash
docker compose exec homeassistant mkdir -p /config/custom_components
docker compose cp custom_components/domusmind homeassistant:/config/custom_components/
docker compose restart homeassistant
```

On any other installation, copy the folder to `/config/custom_components/domusmind` and restart Home Assistant.

## 4. Configure

1. **Settings → Devices & services → Add integration → DomusMind**. Enter the address and credential. The test
   uses neither camera nor model.
2. **Settings → Voice assistants**: create or edit an assistant in Portuguese and choose **DomusMind** as the conversation
   agent.
3. Optional: enable "Prefer handling commands locally" in the assistant, **or** "Try Home Assistant's native commands first" in the
   DomusMind options. One of the two is enough. In both cases, expose only the desired entities to Assist.
4. For local voice, configure [Whisper and Piper](https://www.home-assistant.io/voice_control/voice_remote_local_assistant/)
   in the same assistant.

## 5. Authorize the terminal

1. Ask a question through the satellite. The answer will be that the terminal is not authorized.
2. In the dashboard, under **Terminals**, the refused origin appears for registration. Check that it is your device, give it a name and room, and
   choose the cameras and permissions.
3. Repeat the question. The link through `device_id` is enough. "Link a terminal", in the integration options, is optional and
   adds one more check.

Assist **by text** does not report a device. To use it, tick "Accept general questions without an identified terminal".
Even then, it cannot access cameras or devices.

## 6. Check

| Phrase | Expected |
|---|---|
| "Quanto é sete vezes oito?" (What is seven times eight?) | answer from the model |
| "O que você vê no escritório?" (What do you see in the office?) | capture from the authorized camera |
| "E agora?" (And now?) | new capture from the same camera |
| "Na câmera da garagem, há alguém?" (On the garage camera, is anyone there?), with no camera there | notice that there is no camera; no other camera is used |

## YAML alternative

Use [ha-rest.yaml](../../studio/integrations/ha-rest.yaml) and
[ha-automation.yaml](../../studio/integrations/ha-automation.yaml), which call v1. It accepts only `VOICE_TOKEN`.

1. Merge `ha-rest.yaml` into `configuration.yaml`. In `secrets.yaml`, set `domus_header: "Bearer <VOICE_TOKEN>"`.
2. Create the automation and replace `SUBSTITUA_PELO_DEVICE_ID` with the `device_id` values registered under **Terminals**.

With both the YAML and the component active, the automation's phrases are handled only by the automation. Preferably keep just one of the two.

## Diagnostics

| Symptom | What to check |
|---|---|
| "The Studio did not answer" | address, shared network and, on Windows, whether the Studio container is running |
| "Credential rejected or voice bridge off" | token and the "Enable the voice bridge" option |
| "Este terminal ainda não foi autorizado" (this terminal has not been authorized yet) | registration under **Terminals** and the link in the options |
| "Esta credencial não atende esse terminal" (this credential does not serve that terminal) | use `ASSIST_TOKEN` in Home Assistant |
| Asks for a new credential | the Studio refused the saved token; enter the current one |
| Text question refused | the option for questions without an identified terminal |

The dashboard has a **Diagnostics** screen, with a report that contains no names, addresses or questions. "Connected" means there was a
valid request in the last 10 minutes, not that the audio was heard.

## Remove

1. Choose another agent in the voice assistant.
2. Remove the DomusMind integration under **Devices & services**.
3. Delete only the `/config/custom_components/domusmind` folder and restart Home Assistant.
4. In the dashboard, revoke the terminals.
