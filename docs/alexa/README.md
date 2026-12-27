# Alexa: Set up and use

Guide for anyone who wants to use Domus with a standard Echo device. The Echo is not modified, and your lights and routines remain unchanged. The dashboard includes a summary of this guide on the **Help** screen, which also shows which steps have already been completed.

**Status on December 24, 2026:** tested with a simulated Alexa. Not yet tested with the real Amazon service and a real Echo.

## How it works

You speak to the Echo → Amazon sends the text to **your website** → your home computer fetches the question, consults the AI, and answers → the Echo speaks the answer.

| Component | What it is | Cost |
|---------|-----------|------|
| "Central Domus" Skill | Voice app, in test mode, only in your account | Free |
| Bridge Website | Django system hosted on your server | Included, if your plan supports Python |
| Agent | Runs in Docker, alongside Studio | Free |

The computer, Docker, and Ollama must be powered on for Domus to respond.

# Part 1 · Setup (once)

Have ready: the **Echo's** Amazon account, access to the dashboard, FTP and SSH for your hosting service, and Studio already responding in the dashboard.

## 1. Prepare Studio

1. Open <http://localhost:8787>. If a model selection prompt appears, choose one and click **Use this model**.
2. In **Assistant**, check **Enable the voice bridge (Alexa and Assist)**. To use a camera, also check **Allow camera use by voice**.
   Save the settings.

✅ *Check:* In **Help → Check steps**, the first two lines show ✓.

## 2. Create the Skill

1. Log in to <https://developer.amazon.com/alexa/console/ask> using your Echo account and click **Create Skill**.
2. Name: `Central Domus`. Primary language: **Portuguese (BR)**.
3. Type: **Custom**. Hosting: **Provision your own**. Initial template: **Start from Scratch**.
4. Open **Interaction Model → JSON Editor**. In the Domus dashboard, go to **Help**, click **Copy skill model**, and paste it into the editor, replacing everything.
5. Save and click **Build**. Wait for the success notification.
6. Copy the **Skill ID**: it starts with `amzn1.ask.skill.` and appears in the **Endpoint** section.

Button names may vary slightly as they are from Amazon.

✅ *Check:* The Build completes without errors.

## 3. Publish the Website

**On a VPS**: Follow [Bridge in Docker](../kinghost/docker.md#on-a-vps) and, in the rest of this guide, replace `https://nazaap.com/domus` with its address.

**On KingHost**: Follow **steps 2 to 5** of [Publish on KingHost](../kinghost/README.md#2-create-the-application-on-kinghost). You'll need the Skill ID. At the end, save the line `RELAY_TOKEN=...`, which is a password.

✅ *Check:* `https://nazaap.com/domus/` displays "Domus no ar." (Domus is online)

## 4. Connect the Home Computer

1. In `studio/.env`, add:

   ```env
   RELAY_URL=https://nazaap.com/domus
   RELAY_TOKEN=valor_gerado_no_site
   ```

2. Run `./INICIAR.ps1` on Windows, or `bash iniciar.sh` in WSL. With `RELAY_URL` filled, it also starts the agent.

✅ *Check:* In **Help → Check steps**, "Agent connected to the website" shows ✓.

## 5. Link the Skill to the Website

1. In the Alexa console, go to **Endpoint** and select **HTTPS**.
2. In **Default Region**, enter `https://nazaap.com/domus/alexa/`. **The trailing slash is mandatory.**
3. In the certificate, select the option for a trusted authority ("My development endpoint has a certificate from a trusted certificate authority"). Save.
4. In **Test**, change **Off** to **Development**. Do not publish to the store.

## 6. Authorize the Echo

1. Say **"Alexa, abrir Central Domus"** (Alexa, open Central Domus). The expected response is "Este aparelho ainda não foi autorizado" (This device has not been authorized yet).
2. On the server, via SSH, view the device code and authorize it:

   ```bash
   cd /home/nazaap/apps_wsgi && source env_domus/bin/activate && cd domus
   python manage.py aparelhos
   python manage.py aparelhos --autorizar CODIGO_DE_64_CARACTERES
   ```

3. In the dashboard, under **Terminals**, register the same code with type **Original Echo (skill)**. Check **General questions**. If the AI is Gemini, check **Allow this terminal to use Gemini**. Optionally, also check **Use camera** and the permitted camera.

✅ *Check:* "Alexa, abrir Central Domus" gets the response "Domus pronto" (Domus ready). After the first question, all steps in **Help** show ✓.

For another Echo under the same account, repeat only step 6.

# Part 2 · Using in Daily Life

The skill only accepts Brazilian Portuguese. Start with **"Alexa, abrir Central Domus"** and wait for a response.

| Say | What happens |
|---|---|
| "pergunte quanto é sete vezes oito" (ask how much is seven times eight) | answers a general question |
| "me explique por que o céu é azul" (explain to me why the sky is blue) | same, with a different phrase |
| "verifique a câmera" (check the camera) | takes a new photo and describes it |
| "na câmera, há uma pessoa" (on the camera, is there a person) | answers about the new photo |
| "na câmera do escritório, há uma caixa" (on the office camera, is there a box) | uses the camera in that room, if permitted |
| "resultado" (result) | repeats the last answer, for up to 50 seconds |
| "sair" (exit) | returns to the normal Alexa |

- **Start general questions with "pergunte" (ask) or "me explique" (explain to me).** Without this, Alexa might not understand.
- **Taking too long?** Domus says it's processing. Wait a few seconds and say "resultado". This is common on the first question of the day, while the model loads.
- **Lights and routines stay outside Central Domus:** say "Alexa, acenda a luz do escritório" (turn on the office light), as usual.
- **Webcams do not work by voice.** The EMEET is only used through the dashboard; for voice, use a camera registered in **Vision**.

## Useful Tips

- Anyone near the Echo can ask, including about the camera. Grant camera access only where it makes sense.
- The question and answer in text pass through Amazon and your website. Photos do not.
- The AI can make mistakes. Do not rely on its answers for security, gates, or alarms.

# Part 3 · When Something Doesn't Work

Start with **Help → Check steps** and then **Diagnostics → Check now**.

| What you hear or see | What to do |
|---|---|
| Alexa cannot find Central Domus | Skill in **Development**, same account as the Echo, Brazilian Portuguese language, and Build completed |
| "Houve um problema com a resposta da skill" (There was a problem with the skill's response) | Endpoint with `/alexa/` and trailing slash; website is up; check the hosting error log |
| "Este aparelho ainda não foi autorizado" (This device has not been authorized yet) | Step 6, item 2 |
| "O Domus não autorizou este pedido" (Domus did not authorize this request) | Step 6, item 3, and the voice bridge from Step 1 |
| "O computador do Domus está desligado ou sem internet" (The Domus computer is off or has no internet) | Turn on the computer and Docker; check Step 4 |
| "Ainda estou processando" (I'm still processing) several times | Model is too large; choose a smaller one in **Assistant** |
| Answers about the wrong camera | Name the room, and check its name in **Vision** |
| Diagnostics: "The website refused the RELAY_TOKEN" | The value in `studio/.env` differs from what is in the site's `.env` file |

## Pause or Remove

- **Pause:** Uncheck **Enable the voice bridge (Alexa and Assist)** in **Assistant**.
- **Block an Echo:** Revoke it in **Terminals**.
- **Remove everything:** See [Shutdown](../kinghost/README.md#shutdown). Alexa continues to function normally.

The AWS Lambda alternative is in [ALEXA.md](../voice-1.1/ALEXA.md).
