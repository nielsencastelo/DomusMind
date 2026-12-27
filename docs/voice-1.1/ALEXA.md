# Original Echo: the Central Domus skill

**Recommended path:** [your own site](../alexa/README.md), with no AWS and no tunnel. This document describes the
alternative that uses Lambda.

The Echo remains an Alexa device. The skill only carries questions to the Studio. No firmware, link or routine is changed.
The step-by-step instructions for Cloudflare, Lambda and the Amazon console are in steps 5 and 6 of [VOZ.md](../../studio/VOZ.md).

**Status:** Lambda and phrases tested with simulated calls. Nothing was published and no Echo was used.
Creating the services on Amazon, AWS and Cloudflare may cost money and depends on your authorization.

## Path

Echo → Amazon → Lambda → protected tunnel → `POST /voice` (port 8011) → Studio. This path uses the internet even with a local model.

| Protection | Where |
|---|---|
| Skill ID checked | Lambda, `SKILL_ID` |
| Device on the list | Lambda, `ALLOWED_DEVICES`, and **Terminals** in the Studio |
| Tunnel access | Cloudflare Service Token |
| Bridge token | `VOICE_TOKEN` |
| HTTPS only, `/voice` only, no redirects | Lambda |

If you decide to use the tunnel, allow only `POST /voice` on port 8011 and block all other paths. Never expose the dashboard (8787), the backend, the database, the camera or Ollama.

## Updating from 1.0

1. Paste the new [lambda_function.py](../../studio/integrations/lambda_function.py) and Deploy. The variables are the same.
2. Paste the new [pt-BR.json](../../studio/integrations/pt-BR.json) and run the Build again. The phrases with "entrada" (entrance) were removed, because the
   camera may not see the entrance.
3. In the dashboard, register the Echo under **Terminals**, type "Original Echo (skill)", with the same 64-character hash used in Lambda.
   Choose its cameras and permissions.

Before the first registration, v1 accepts local questions from the devices allowed in Lambda.
Vision and Gemini require registration in the Studio. After the first Echo, the list remains mandatory
even if the last device is deleted.

## Authorizing an Echo

1. Say "Alexa, abrir Central Domus" (open Central Domus). The answer should be "Este aparelho ainda não foi autorizado" (this device has not been authorized yet).
2. In CloudWatch, look for "Dispositivo pendente" (pending device) at the exact time. Copy the hash to `ALLOWED_DEVICES`.
3. Register the same hash in the Studio. The Amazon simulator has a different hash.

The hash identifies the device, not the person. Anyone near the Echo can ask questions.

## Phrases

| Say | Result |
|---|---|
| "Alexa, abrir Central Domus" (open Central Domus) | opens the skill |
| "na câmera, há uma cadeira" (on the camera, is there a chair) | new capture from the authorized camera |
| "verifique a câmera" (check the camera) | description of the scene |
| "resultado" (result) | last answer for that device, for up to 50 s, without a new photo |
| "pergunte quanto é sete vezes oito" (ask what is seven times eight) | general question |
| "sair" (exit) | closes the skill |

Amazon waits about 8 s. The Studio answers within 3.4 s with the result or a pending notice, and Lambda gives up at 5 s.

If the device is authorized for more than one camera, name the room. v1 has no clarification dialog.

## Sonoff

- Sonoff devices stay in Alexa, **outside the skill**: "Alexa, acenda a luz do escritório" (turn on the office light).
- Do not use Home Assistant to expose to Alexa devices that it already controls. That creates duplicate names.
- The skill does not turn anything on or off. Voice actions from the Studio exist only in v2, disabled by default and limited to authorized entities.
- If a Sonoff fails, test it outside the skill and in eWeLink. If only the skill fails, see **Diagnostics** in the dashboard. They are independent paths.
- After installing, repeat one light and one routine that already worked.
