# Alexa: Set up and use

Guide for users who want to use Domus with a standard Echo device. The Echo is not modified, and your lights and routines remain unchanged. The dashboard includes a summary of this guide on the **Help** screen, which also shows which steps have already been completed.

## How it works

You speak to the Echo → Amazon sends the text to **your website** → your home computer searches for the query, consults the AI, and generates a response → the Echo speaks the response.

| Component | What it is | Cost |
|---------|-----------|------|
| "Central Domus" Skill | Voice app, in test mode, only in your account | Free |
| Bridge Website | Django system hosted on your server | Included, if your plan supports Python |
| Agent | Runs in Docker, alongside Studio | Free |

The computer, Docker, and Ollama must be powered on for Domus to respond.

# Part 1 · Setup (once)

Have ready: your Amazon **Echo account**, access to the dashboard, FTP and SSH for your hosting service, and Studio already responding in the dashboard.

## 1. Prepare Studio

1. Open <http://localhost:8787>. If a model selection prompt appears, choose one and click **Use this model**.
2. In **Assistant**, check **Enable voice bridge**. To use camera, also check **Allow camera access via voice**.
   Save the settings.

✅ *Check:* In **Help → Verify Steps**, the first two lines show ✓.

## 2. Create the Skill

1. Log in to <https://developer.amazon.com/alexa/console/ask> using your Echo account and click **Create Skill**.
2. Name: `Central Domus`. Primary language: **Portuguese (BR)**.
3. Type: **Custom**. Hosting: **Provision your own**. Initial template: **Start from Scratch**.
4. Open **Interaction Model → JSON Editor**. In Domus dashboard, go to **Help**, click **Copy Skill Model**, and paste it into the editor, replacing everything.
5. Save and click **Build**. Wait for the success notification.
6. Copy the **Skill ID**: it starts with `amzn1.ask.skill.` and appears in the **Endpoint** section.

Button names may vary slightly as they are from Amazon.

✅ *Check:* The Build completes without errors.

## 3. Publish the Website

**On VPS**: Follow [Bridge in Docker](../kinghost/docker.md#on-a-vps), and replace `https://nazaap.com/domus` with your actual domain address.

**On KingHost**: Follow steps 2 to 5 of [Publish on KingHost](../kinghost/README.md#2-create-the-application-on-kinghost). You'll need the Skill ID. At the end, save the line `RELAY_TOKEN=...`, which is a password.

✅ *Check:* `https://nazaap.com/domus/` displays "Domus no ar." (Domus is online)

## 4. Power on the Home Computer

1. In `studio/.env`, add:

   ```env
   RELAY_URL=https://nazaap.com/domus
   RELAY_TOKEN=valor_gerado_no_site
   ```

2. Run `./INICIAR.ps1` on Windows, or `bash iniciar.sh` in WSL. With `RELAY_URL` filled, it also starts the agent.

✅ *Check:* In **Help → Verify Steps**, "Agent connected to site" shows ✓.

## 5. Link the Skill to the Website

1. In the Alexa console, go to **Endpoint** and select **HTTPS**.
2. In **Default Region**, enter `https://nazaap.com/domus/alexa/`. **The trailing slash is mandatory.**
3. In the certificate, select the option for a trusted authority ("My development endpoint has a certificate from a trusted certificate authority"). Save.
4. In **Test**, change **Off** to **Development**. Do not publish to the store.

## 6. Authorize the Echo

1. Say **"Alexa, abrir Central Domus"**. The expected response is "This device has not yet been authorized."
2. On the server, via SSH, view the device code and authorize it:

   ```bash
   cd /home/nazaap/apps_wsgi && source env_domus/bin/activate && cd domus
   python manage.py aparelhos
   python manage.py aparelhos --autorizar CODIGO_DE_64_CARACTERES
   ```

3. In the dashboard, under **Terminals**, register the same code with type **Original Echo (skill)**. Check **General Questions**. If using Gemini as AI, check **Allow this terminal to use Gemini**. Optionally, check **Access camera** and select the permitted camera.

✅ *Check:* Saying "Alexa, abrir Central Domus" returns "Domus ready." After the first question, all steps in **Help** show ✓.

For another Echo under the same account, repeat only step 6.

# Part 2 · Using in Daily Life

The skill only accepts Brazilian Portuguese. Start with **"Alexa, abrir Central Domus"** and wait for a response.

| Say | What happens |
|---|---|
| "pergunte quanto é sete vezes oito" | answers a general question |
| "me explique por que o céu é azul" | same, with a different phrase |
| "verifique a câmera" | takes a new photo and describes it |
| "na câmera, há uma pessoa" | responds based on the latest photo |
| "na câmera do escritório, há uma caixa" | uses the camera in that room, if permitted |
| "resultado" | repeats the last response for up to 50 seconds |
| "sair" | returns to normal Alexa functionality |

- **Start general questions with "pergunte" or "me explique".** Without this, Alexa might not understand.
- **It took too long?** Domus says it's processing. Wait a few seconds and say "resultado". This is common on the first question of the day, while the model loads.
- **Lights and routines are outside Central Domus:** Say "Alexa, acenda a luz do escritório" as usual.
- **Webcam does not work by voice.** EMEET is only used through the dashboard; for voice, use a camera registered in **Vision**.

## Useful Tips

- Anyone near the Echo can ask, including about the camera. Grant camera access only where it makes sense.
- The question and answer in text pass through Amazon and your website. Photos do not.
- The AI can make mistakes. Do not use responses for security, doors, or alarms.

# Part 3 · When Something Doesn't Work

Start with **Help → Check Steps** and then **Diagnosis → Check Now**.

| What you hear or see | What to do |
|---|---|
| Alexa cannot find Central Domus | Skill in **Development**, same account as the Echo, Brazilian Portuguese language, and Build set |
| "There was a problem with the skill's response" | Endpoint with `/alexa/` and trailing slash; website is up; check hosting error logs |
| "This device has not been authorized yet" | Step 6, item 2 |
| "Domus did not authorize this request" | Step 6, item 3, and the voice bridge from Step 1 |
| "Domus computer is off or has no internet" | Turn on the computer and Docker; check Step 4 |
| "I'm still processing" repeated multiple times | Model is too large; choose a smaller one in **Assistant** |
| Responds about the wrong camera | Specify the room, and verify the room name in **Vision** |
| Diagnosis: "The site rejected the RELAY_TOKEN" | The value in `studio/.env` differs from what is in the site's `.env` file |

## Pause or Remove

- **Pause:** Uncheck **Enable Voice Bridge** in **Assistant**.
- **Block an Echo:** Revoke it in **Terminals**.
- **Remove everything:** See [Shutdown](../kinghost/README.md#shutdown). Alexa continues to function normally.

The AWS Lambda alternative is in [ALEXA.md](../voice-1.1/ALEXA.md).
