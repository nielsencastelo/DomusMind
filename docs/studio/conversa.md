# Talk by voice in the dashboard

Domus listens through the microphone, sees through the webcam or a network camera, and answers aloud, without Alexa. It uses the Gemini API.

## Before you start, only once

1. Docker Desktop open. Run `./INICIAR.ps1` and sign in with the `ADMIN_TOKEN` from `studio/.env`.
2. In **Assistant**: choose Gemini for Text, Vision, and Panel voice; fill in the key; tick **Allow sending the frame
   to Gemini**; leave **Strict local mode** unticked. Save.

## Demo script

1. Close Teams, Zoom, and OBS, which can hold the camera. Use Chrome or Edge at <http://localhost:8787>.
2. In **Home**, click **Talk by voice** and allow the camera and microphone.
3. Check the webcam and microphone in the two lists. The bar next to the button moves when you speak.
4. Wait for "Listening… go ahead". Speak and pause: one second of silence ends your turn.

| Say | Shows |
|---|---|
| "What are you seeing?" | vision |
| Show an object: "What am I holding?" | a new photo for each question |
| "And what color is it?" | conversation memory |
| "Who is speaking?" | [voice recognition](../vozes/README.md), if enabled |
| "Why is the sky blue?" | a general question, without mentioning the image |
| "End conversation" | exits and turns off the microphone |

## Interrupt, change screens, and choose the camera

- **Interrupt:** talk over it ("stop talking", or go straight to the next question), click **Stop talking**, or press Esc.
- **Other screens:** the conversation continues, with a fixed notice in the corner to go back or end it.
- **Camera:** the conversation sees through the selected tab, either a network camera or **Webcam**. If you have never chosen one, it uses the webcam.
  "Look at the backyard" uses the camera mentioned, and "where is the dog?" searches all of them; if it will take long, it tells you. The images used appear in the answer.
- **Who is in charge:** once your voice is enrolled, only it gives orders. [How it works](../vozes/README.md).

## Speak your own way

There is no right phrase: "brighten it up in here", "now turn off the other one", "turn everything off", "who is next to me?", "and her clothes?". A request and a question
can come together: "turn on the light and tell me the news". Gate, pump, and heater ask for confirmation. For later or for always, ask for a [routine](../rotinas/README.md): "turn off the light every day at 10 p.m.".

**Multiple microphones:** in **Home microphones**, tick the ones that should listen and say where they are, such as `Escritório`. They all listen together, and the one that captured
best relative to its own noise wins. "Turn on the light" turns on the one in the room you spoke from, if there is only one. Up to six, connected to this computer;
all of them turn off when the conversation ends.

## Without internet

In **Assistant → Where Domus thinks**, choose **Everything on this computer**. Installation and differences: [the project's AIs](../ia/README.md).

## Languages

Speak in Portuguese, English, or Spanish: it answers in the same language. "Answer in English" fixes the conversation language; "speak Portuguese" undoes it.

## Internet

In **Assistant → Privacy and permissions**, tick **Allow internet lookups**. Then ask: "check the site exemplo.com.br" or "what is
today's news?". The sources appear below the answer. The question goes to Google, and the search may cost money.

## Sound output

In **Home**, click **Test sound**: three notes play and the list of outputs appears. The choice is saved in the browser.

- It applies to the Gemini voice and to the test. The browser voice always uses the default Windows output.
- If the chosen output disappears, the dashboard uses the default one and tells you.
- Choosing the output requires Chrome or Edge.

## Problems

| Symptom | What to do |
|---|---|
| Stuck on "Listening" | another microphone in the list; permission in the browser padlock |
| Misunderstands or answers on its own | move the microphone closer; lower the speaker volume; reduce the room noise |
| Robotic voice | the Gemini voice failed and the browser voice took over; the notice gives the reason |
| "Strict local mode" | untick it in **Assistant** |
| Error 429 | Gemini key quota; wait or use another key |
| No internet | it does not work; in **Assistant**, set Text and Vision back to Ollama and use the keyboard |

## Privacy and cost

- With each question, the recording goes to Google. If the camera is ticked, a photo from the active one also goes. The dashboard does not save anything to disk.
- Tell whoever is in the room. Usage is billed or deducted from the key's quota.
- Nothing is sent while nobody is speaking.
