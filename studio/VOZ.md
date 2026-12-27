# DomusMind Studio 1.1 · Voice and automation

**Alexa without AWS or Cloudflare:** [Alexa guide](../docs/alexa/README.md), instead of steps 5 and 6.

Short guides: [Home Assistant](../docs/voice-1.1/INSTALACAO_HA.md) · [Alexa](../docs/voice-1.1/ALEXA.md) ·
[bridge contract](../docs/voice-1.1/CONTRATO_V2.md). This file details the external steps.

## 1 · Test on the Precision before opening the skill

In Studio, select models, confirm one real question and one real capture, and save. Enable the voice bridge. Enable Hikvision queries by voice only if you accept that anyone near the authorized Echo may hear the description. Both controls start disabled.

In the studio directory, use the host's local Python (py -3 on Windows or python3 on WSL).

```bash
python3 test_voice_local.py ask
python3 test_voice_local.py camera "Há alguma caixa na imagem?"
python3 test_voice_local.py result
```

Before the first Echo, the unregistered test accepts local text. The camera option asks for authorization and captures nothing. To test vision, register the SHA-256 hash of `local-dm-test` as a test Echo and link a synthetic camera. After the first registration, devices outside the list receive 403, even after the last Echo is deleted. The script uses VOICE_TOKEN from studio/.env, separate from ADMIN_TOKEN. The Echo receives only text, no photos. A query takes up to 3.4 seconds before returning a wait message. The task has a logical limit of 35 seconds. Say “resultado” (“result”) within 50 seconds of the query. If the session expires, open it again. Use the same Echo. Each terminal keeps only its most recent result. Do not enable multiple workers.

## 2 · Choosing a terminal

**Original Echo Dot 4** — keep the current software and links. Say “Alexa, abrir Central Domus” (“Alexa, open Central Domus”) and then “na câmera, quantas pessoas estão visíveis?” (“on the camera, how many people are visible?”) or “pergunte por que o céu é azul” (“ask why the sky is blue”). Say “sair” (“exit”) before Sonoff commands. Test the pronunciation in the pt-BR simulator. This does not replace the wake word. This path uses Amazon, AWS, and the external proxy, even when the model is local. To build the skill, use steps 5 and 6 below. All JSON, Lambda, and YAML files are in studio/integrations. The secrets for this installation are in studio/.env.

**Home Assistant satellite** — take advantage of Echo Dot Assist's protocol integration, without installing firmware code on the Precision. The already working satellite can be connected to Assist through ESPHome, and HA phrases trigger Studio. Step 8 is independent of Lambda. The two terminals can coexist. You do not need Echo Dot Assist to configure the skill. There is no firmware image in this package.

## 3 · Camera configuration

The bridge uses only the cameras ticked for the terminal in Terminals. The main one is configured in Vision, which also accepts others. The image is not persisted in the volume. The AI provider may have its own retention policies. The browser webcam is not accessible to the skill. pt-BR.json does not mention rooms. With one authorized camera, you can say “verifique a câmera” (“check the camera”) without naming the room.

## 4 · Home Assistant network

If HA is in the original Compose and Studio is in the separate project, the hostname studio will not be resolved automatically. The recommended way is the compose.ha.yaml file, described in [INSTALACAO_HA.md](../docs/voice-1.1/INSTALACAO_HA.md#2-network). As a temporary alternative, to attach the original instance to the Studio network, run this from the DomusMind root on WSL, with both running:

```bash
docker network connect domus-studio_default "$(docker compose ps -q homeassistant)"
```

The network is the default one created by the studio Compose. If you customized names, check docker network ls. Repeat this after recreating the HA container, or configure a shared external network in the Compose files. To undo it, use docker network disconnect with the same arguments before shutting down Studio. Trust only authorized containers on this network. If you use another host, you need a protected route to the voice port. Do not use the administrative port. This connection is not needed for the HA state button when HA_URL already works.

## 5 · Connect Lambda to the home server

To use the original Echo, Lambda must reach the bridge. The example uses your own domain managed by Cloudflare, Cloudflare Tunnel, and Access. If you only want Home Assistant on the local network, skip steps 5 and 6.

1. Choose a dedicated subdomain, for example voz.seudominio.com. In Cloudflare Zero Trust, create a Service Token named domus-lambda. Copy the Client ID and Client Secret to a vault and note the expiration date.
2. In Access → Applications, create a Self-hosted application for the entire hostname. Use a **Service Auth** policy that includes only this Service Token, with no Bypass or public access. Configure the protection before publishing the hostname.
3. In Networks → Connectors → Cloudflare Tunnels, create a managed tunnel. Install cloudflared as a service on the same system where 127.0.0.1:8011 works. Follow the command generated by the Cloudflare dashboard for your system. Do not share the installation token. On WSL, test connectivity and make sure the service starts with the host.
4. Add a published application route for the subdomain with HTTP origin http://127.0.0.1:8011. The external URL will be https://voz.seudominio.com/voice. Never route to the dashboard, the general backend, the database, or the camera.
5. Without credentials, an external test POST must be blocked by Access (403 or an authentication redirect). If the bridge receives it directly and returns 422, review the policy. If you get 200, disable the route until it is fixed. The bridge also requires an independent Authorization Bearer. Disable caching for this host and avoid logging content.
6. See [Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/get-started/create-remote-tunnel/) and [Service Tokens](https://developers.cloudflare.com/cloudflare-one/access-controls/service-credentials/service-tokens/). Review AWS, domain, and provider costs before enabling it.

## 6 · Create the private development skill

1. Sign in to the [Alexa Developer Console](https://developer.amazon.com/alexa/console/ask) with the same Amazon account as the Echo. Create a Custom skill, Brazilian Portuguese, self-provisioned, with an empty starting template. Use the name Central Domus. Copy the Skill ID.
2. In Build → Interaction Model → JSON Editor, paste pt-BR.json. Save and run Build Model. The invocation name is “central domus”. If the pronunciation is recognized inconsistently, change the name in the skill, rebuild, and test. A free-form question must start with “pergunte” (“ask”) or “me explique” (“explain to me”).
3. In [AWS Lambda](https://console.aws.amazon.com/lambda/), select **us-east-1** and create a Python 3.12 function with a basic execution and logging role. Do not create a Function URL. Paste lambda_function.py, set the handler to lambda_function.handler, and click Deploy. Configure 256 MB, a 7 s timeout, and no VPC for this example. If you use a VPC, ensure outbound HTTPS.
4. Add the Alexa Skills Kit trigger with Skill ID verification enabled and enter the exact ID. In Configuration → Environment variables, add the table below. The function does not need the RTSP password or the Gemini keys. Restrict who can read the secrets and logs.
5. Copy the function ARN. In the Developer Console, under Endpoint, select AWS Lambda ARN and fill in the default and the North America region if shown. Save. In Test, enable Development. You do not need to publish to the store to test on the same account.
6. Say “Alexa, abrir Central Domus” (“Alexa, open Central Domus”) to the physical Echo. The first attempt should answer that the device is not authorized yet. In Monitor → CloudWatch Logs, look for “Dispositivo pendente” (“Pending device”) at the exact time of the test. Copy the Echo's 64-character hash to ALLOWED_DEVICES and register it in Studio under Terminals, type “Original Echo (skill)”. Use only the verified device. The simulator will have a different hash. Check the account and the pt-BR language if the skill does not open. The hash identifies the device, not the person.
7. Open the skill again, say “verifique a câmera” (“check the camera”), wait for the answer, and say “resultado” (“result”) if asked. Then say “pergunte quanto é sete vezes oito” (“ask what seven times eight is”). Finish with “sair” (“exit”). Outside the skill, test your usual Sonoff command. If necessary, reopen the skill to ask for the result before 50 s.

| Lambda variable | Value |
|---|---|
| SKILL_ID | ID that starts with amzn1.ask.skill. |
| ALLOWED_DEVICES | Initially pending. Then the device hash. Multiple hashes separated by commas without spaces. Register the same ones in Terminals |
| VOICE_URL | https://voz.seudominio.com/voice |
| VOICE_TOKEN | Same VOICE_TOKEN as in studio/.env |
| CF_ID | Service Token Client ID |
| CF_SECRET | Service Token Client Secret |

Alexa's deadline is usually about eight seconds, and progressive messages do not extend it. Lambda uses a 5 s socket timeout, and the bridge returns a pending state if necessary. A slow network or a cold start can still cause a timeout. The skill does not send unsolicited responses. “Tem alguém na câmera” (“Is there anyone on the camera”) is a visual command. “Pergunte se tem alguém em casa” (“Ask if there is anyone at home”) is general text and does not open the camera.

Amazon references — [Lambda and region](https://developer.amazon.com/en-US/docs/alexa/custom-skills/host-a-custom-skill-as-an-aws-lambda-function.html), [slots](https://developer.amazon.com/en-US/docs/alexa/custom-skills/slot-type-reference.html), [simulator](https://developer.amazon.com/en-US/docs/alexa/devconsole/test-your-skill.html), [response deadline](https://developer.amazon.com/en-US/docs/alexa/custom-skills/send-the-user-a-progressive-response.html).

## 7 · Sonoff and other devices

In this section, Compose commands, .env, and registration by room refer to the root of the original project. Studio has its own credentials in Automation and does not automatically import the HA token from the original project.

**To keep what already works, the first row of the table is enough.** The rest lets Home Assistant and the DomusMind chat also control selected devices.

| Situation | What to do |
|---|---|
| Alexa already turns on the Sonoff devices | Keep the current integration, names, and routines. Do not expose the same Home Assistant devices to Alexa again. |
| Traditional Wi-Fi Sonoff on eWeLink | Check the model and firmware in the list for [SonoffLAN](https://github.com/AlexxIT/SonoffLAN), a community integration. In Home Assistant Container, install [HACS](https://www.hacs.xyz/docs/use/download/download/) on the correct instance, search for SonoffLAN, download it, restart, add the Sonoff integration under Devices & services, and follow the eWeLink authentication. Start with a lighting relay. Check in the app that the Alexa link still works. |
| Sonoff Matter | If it is already on a controller, use multi-admin sharing to add it to [Home Assistant Matter](https://www.home-assistant.io/integrations/matter/). The Container installation requires a separate Matter server and a suitable network. Do not reset it to test. |
| Sonoff Zigbee on an existing hub | Look for the hub's specific integration. Pairing again may remove the device from the previous network. Keep it on the current hub while you check compatibility. |
| Other devices | Record the manufacturer, model, protocol, room, current integration, HA entity, allowed actions, and state feedback test. Do not assume universal support. |

To connect Home Assistant, Sonoff, and other devices, follow [devices](../docs/studio/aparelhos.md). Avoid smart plugs with critical equipment.

## 8 · Home Assistant satellite

[Echo Dot Assist](https://github.com/Gamer92000/echo-dot-assist) replaces the Alexa client on the modified device. The project states that installation is manual and that voice is not yet fully validated for the Echo Dot 4 Brownie. Do not alter your main Echo. This step assumes an already working satellite, or another Assist device that provides device_id. The package does not flash firmware.

1. In HA, configure Assist in Portuguese and first test it with Home Assistant's own agent. For local speech, use [Whisper and Piper through Wyoming](https://www.home-assistant.io/voice_control/voice_remote_local_assistant/).
2. In Devices & services, add the satellite through ESPHome when discovered and select the assistant. See the [satellite guide](https://github.com/Gamer92000/echo-dot-assist/wiki/In-Home-Assistant).
3. Install the DomusMind agent and authorize the terminal as described in [INSTALACAO_HA.md](../docs/voice-1.1/INSTALACAO_HA.md). It allows free-form questions, “what about now?”, and clarifications.
4. If you prefer fixed phrases, use the YAML alternative described in the same guide.

What was reused from the project is in [REUSO.md](../docs/voice-1.1/REUSO.md).

## 9 · Rollback

Disable the skill test, the Lambda trigger, the service token, and the tunnel route. Disable the voice controls in Studio. Remove the specific automations if necessary. Recheck the lighting and the Alexa routines. Do not reset devices. To take Studio back to 1.0, follow [ROLLBACK.md](../docs/voice-1.1/ROLLBACK.md).
