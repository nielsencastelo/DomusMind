# Decisions

## December 27, 2026 · 1.6.0 · Dashboard windows, menus and notices

Origin: user request for a more professional interface, without the browser's plain message boxes.

| Decision | Why |
|---|---|
| `web/dialog.js` replaces `confirm()` and `prompt()` with native `<dialog>` windows, without a library | Same look as the dashboard, translated, and compatible with the CSP |
| When deleting, the question names the item and focus starts on **Cancel** | An absent-minded Enter deletes nothing |
| Cards show up to two actions; the others, and the ones that delete, go into the "⋯" menu | Deleting had the same prominence as editing |
| Side menu in groups: Home, Set up and Support. On phones, a drawer | Nine items without order; on phones they took three rows |
| Registering a camera or terminal opens a window, and cameras can now be edited | The forms were always open; fixing a camera required deleting it |
| A saved key is deleted with a button next to the field | It required typing `__DELETE__`, which the API still accepts |
| Permissions are switches; an unsaved change keeps the **Save** bar in view | It was easy to leave without saving |
| Errors have their own color and stay longer; every notice can be closed | They disappeared before being read |
| With a face or voice enrolled, the conversation comes before the greeting box | It is what people open the dashboard for |

🟢 `check_panel.py`, part `janelas`, on desktop and phone sizes. 🔴 Not tested on a real phone or with a screen reader.

## December 27, 2026 · 1.5.0 · Registrations in PostgreSQL and a starting point in `.env`

Origin: user request. **Changes** the earlier rule of keeping registrations in files, and the one that let Studio open without the database. Usage in [banco.md](banco.md).

| Decision | Why |
|---|---|
| Each file became a row in `settings`; `drawers.py` imitates a `Path` | Modules do not know where they write, and the tests keep using files |
| Content remains encrypted in the database | Anyone who copies the database cannot read passwords or faces |
| Without the database, it does not open | Starting empty would make it look as if everything was gone, and people would register over it |
| `.env` only registers new or changed lines | Changes made in the dashboard must not be undone on restart |
| In WSL, `.env` is read, not executed | A camera name with a space and a pipe would become a command |
| A new system only shows the step that is missing | User request: whoever receives the system has to register |
| The brand fills in the video path, in the dashboard and in `.env` | It is the hardest part of the setup |

**Effect:** on the user's computer, 7 registrations were moved and verified, with all three cameras live. In disposable databases, a filled-in `.env` brought back the three cameras and the key; an empty one asked for the AI and a camera.
🟢 `test_seed.py`, `test_bank.py`, `check_panel.py`.

## December 27, 2026 · 1.4.0 · Yoosee: a bridge around a camera defect

Origin: two of the user's cameras would not open, even with the NVR connection on and the right password. Firmware 37.0.14.

| Measured on both | Consequence |
|---|---|
| Every `DESCRIBE` with a password, right or wrong, gets `400 Bad Request` | VLC, ffmpeg and OpenCV cannot open them |
| Direct `SETUP` and `PLAY`, on a new connection and without a password, deliver H.264 over TCP | `yoosee.py` does this and presents itself to OpenCV as an ordinary camera, only on `127.0.0.1` |
| A connection made right after the previous one gets no response: 1 of 8. With a 3 s rest: 8 of 8 | One connection per camera, with a rest; screen, conversation and routines share it |

- If the bridge does not work, the ordinary path is used, over UDP and then TCP.
- The same defect was reported in the [YooFree](https://github.com/Wennington123/YooFree/issues/3) project, which is where the order of requests came from.
- ⚠ The camera delivers video to anyone on the same network without checking the password. This comes from the camera, not from Domus.

**Effect:** 6 of 6 openings, in 3 to 6 s, and 5 to 9 frames per second. 🟢 `test_yoosee.py`. 🔴 Cameras that send H.265 were not tested.

## December 27, 2026 · 1.3.0 · One tab per camera, and no more voices on sign-in

Origin: real use. The new cameras were hidden in a list inside the "Hikvision" tab. And, on sign-in, several voices talked about the cameras.

| Decision | Why |
|---|---|
| Each registered camera is a tab next to the webcam; clicking it shows the live image right away | The user expected it to work like the webcam |
| If the camera does not open, the reason is written where the image would be | The temporary notice disappeared |
| Switching camera tabs during a conversation does not end it | The conversation starts seeing through the new one |

The voices were routine alerts: see [routines](../rotinas/decisoes.md). 🟢 `check_panel.py`.

## December 27, 2026 · 1.2.0 · All cameras live, and Domus knows where to look

Origin: user request: see every camera on screen and say "look at the yard", or say nothing about the place and have it search, like someone running a security system.

| Decision | Why |
|---|---|
| In **Home**, **Home cameras** shows them all live, with a click; the browser remembers the choice | No camera opens by itself the first time |
| Speech says where to look: a name or room, even when poorly transcribed ("quinta" becomes Quintal); without a place, Domus decides whether it needs to search them all | No exact phrase required |
| All images go to the model together, each with its camera name | A single answer that says where it saw something |
| If the search will take long, it says so first and delivers the answer later | Silence looks like a fault |
| A camera that does not accept a connection within 2 s is skipped, and the answer says which one did not respond | One camera that was off delayed them all |
| The footer shows the server version, always with three numbers | User request: the version goes up with every change. A new feature raises the middle number; an adjustment, the last |

**Measurement** with Gemini: choosing where to look, 100 of 100 utterances. With generated images, it found the dog on the right camera in 3 to 4 s and said there was none when there was none.

🟢 `test_knows_where_to_look`, `test_says_when_the_search_will_take_time`, `check_panel.py`. 🔴 Still to be tested with two real cameras together.

## December 27, 2026 · A dedicated transcription model

Origin: the user reported wrong words. **Changes** the choice of `gemini-3.5-flash-lite` for transcription, below.

| | `gemini-3.5-flash-lite` (before) | `gemini-transcribe-1` (now) |
|---|---|---|
| Household phrases, synthetic voice with noise: perfect | 44 of 69 | 52 of 69 |
| Wrong words in those phrases | 9.0% | 4.1% |
| Wrong words, 40 recordings of people reading, with noise | 27.4% | 25.2% |
| Typical time, household phrases | 1.5 s | 1.1 s |
| Silence | invented nothing | invented nothing |

- The names of devices, rooms and cameras are sent as vocabulary, and the three languages as a hint.
- It does not follow instructions. For that reason, anyone who talks over Domus is still heard by Lite, which knows how to ignore the echo.
- If it fails, Lite hears the same utterance: the conversation does not stop.
- 🟡 List price of about US$ 0.19 per hour of speech, on the [pricing page](https://ai.google.dev/gemini-api/docs/pricing) on December 27, 2026.

🟢 `test_transcriber_and_its_fallback`. 🔴 Still to be measured with the user's voice and microphone.

## December 26, 2026 · Live network camera and a conversation that does not hold you up

Origin: real use of the dashboard. The camera name was poorly transcribed, Domus said it had no access to it, it would not stop talking, and the conversation dropped when changing screens.

| Decision | Why |
|---|---|
| The network camera is activated like the webcam: live, and the conversation sees through it | Before, it only took one frame per click, and the conversation always turned on the webcam |
| The dashboard requests one frame after another from `/live` | The browser does not open RTSP, and this keeps the token in the header, out of the address |
| The camera last chosen in this browser applies; with no choice, the webcam | Nothing changes for people who only use the webcam |
| A network camera that is offline does not prevent the conversation | It continues by voice only, with a notice |
| Anything that needs a frame uses what is already live | Saves 1.3 s and another connection |
| Transcription receives the names of devices, rooms and cameras | Measured with synthetic voices and noise: from 25 of 43 correct to 34 of 43; with the new instruction, 54 of 63 |
| An answer made up only of names from the list is discarded | In silence, the model returned the list itself |
| The model receives the list of cameras it can access | It said it had no access |
| Listening during speech measures the echo of each microphone | Otherwise its voice from the speakers would sound like someone talking |

🟢 `test_studio.py`, `test_chat.py`, `check_panel.py`; Hikvision DS-2CD3125G0-IS live on this network. 🔴 Interruption with real speakers and a real microphone.

## December 26, 2026 · Several microphones and Yoosee cameras

| Decision | Why |
|---|---|
| All microphones record the same speech, and the one that heard best relative to its own noise is kept | The sound card and the webcam have different volumes; comparing volume alone would always choose the same one |
| The main one wins when the difference is under 15% | No needless switching |
| The browser stores the list of microphones | Each one's address is only valid there |
| Yoosee is an RTSP shortcut: `/onvif2`, UDP and then TCP | Reports say it only sends video over UDP |

🟢 `test_chat.py`, `check_panel.py` with simulated microphones. 🔴 Still to be tested with the Focusrite and the webcam together, and with a Yoosee.
Routines: [../rotinas/decisoes.md](../rotinas/decisoes.md). **Changes** "No scheduling", below.

## December 26, 2026 · Everything on this computer

Origin: user request to run without the web, keeping Gemini as it is.

| Decision | Why |
|---|---|
| A single switch, which saves the choices and restores them | Nobody has to redo the Gemini configuration |
| The state is kept in `local.json`, and `settings.bin` only receives values the old version knows | Going back a version remains possible |
| The mode only applies with `strict_local` and Ollama for text and vision | The network lock is the same one already tested |
| Whisper `small` and Kokoro on the CPU | The GPU is left for the conversation model |
| `sherpa-onnx` pinned to the 1.x line | 2.x stopped speaking Portuguese with Kokoro |
| Separate installation, `requirements-local.txt` | It is 850 MB that Gemini users do not need |
| With Ollama, it reads the request first and only then answers, and only reads it if the speech suggests devices | Two calls at once competed for the same GPU |
| Without the configured model, it chooses another installed one that can see images | The default `gemma3:4b` was not installed |

🟢 `test_local.py`; a complete conversation on this machine without using Gemini; voice and listening with the network cut. 🔴 Docker not run and human voice not tested.
🟡 The vision of `qwen3.5:4b` got the side wrong in one of two rounds and the object wrong in both; Gemini got them right.

## December 26, 2026 · Gemini usage in the dashboard

Origin: the user wants to save money and is evaluating local models. Before replacing anything, it was necessary to know where the usage is.

- **Diagnostics → Gemini usage:** calls and tokens by type, and searches, for the day and the month. `usage.py`, in `usage.json`, 31 days.
- **Numbers only.** No question, answer or name. A counting error does not interrupt the conversation.
- **No price:** it varies by model, key and date. 🟡 It counts only this Studio, not other programs with the same key.
- 🟡 The day follows the server clock; in Docker, it may be UTC.

🟢 `test_usage.py`.

## December 26, 2026 · Real conversation: context and requests in any words

Origin: user request. Domus should be a fluid chat, with camera, internet and devices, that understands from context and does what is asked.

| Decision | Why |
|---|---|
| General instructions in `chat.py`, and the history sent as a dialogue | Rules for each case left the conversation bureaucratic and blind to context |
| Rules first; if they are not enough, the model reads the request (`panel_request`) | A common command does not wait; "brighten things up", "the other one" and "turn everything off" now work |
| **Changes the old rule** "the model never takes part in operating devices": it now chooses, from a closed list and only from speech | User request. The locks stay on the server |
| Reading the request and answering at the same time | Does not delay the conversation |
| A comment, such as "it's dark", becomes an offer: "Do you want me to turn on…?" | Do not turn lights on without a request |
| No scheduling: it answers that it cannot, instead of promising | The model promised to turn things off "when you leave" |
| Reasoning `low` instead of `minimal` | It got sums right that the other got wrong, at about 0.35 s more |
| Alexa and satellites still use rules only | What an Echo can do has not changed |

**Measured** in `tests/bench/chat_real.py`, with the real Gemini and a simulated house: 19 of 19 utterances correct in two rounds, a median of 0.9 s for requests and about 1.7 s for
questions with an image. 🟡 These are utterances written for the test, over few rounds: no guarantee for every phrase. 🔴 Request reading with Ollama was not measured.

## December 26, 2026 · More direct conversation without false confirmations

Origin: a real conversation with the user. Domus talked about privacy instead of describing who was beside them, swapped the sides and said "Turning on the light" without doing so.

| Decision | Why |
|---|---|
| Describe people (girl, man, clothes, what they are doing) and say only "I don't know them" when the name is missing | The old instruction, "do not identify people", turned into a refusal |
| Left and right are the speaker's | The camera sees the person from the front |
| With more than one face, the model receives who was recognized and on which side of the image, if the name is authorized | Before, with two people, it received nothing |
| "Certo, é, liga a luz" ("Right, uh, turn on the light") becomes a command (`policy.py:SPOKEN`) | That is how people speak; negation and conditions still block |
| "Ligou a luz?" ("Did you turn on the light?") checks the state | It was read as conversation |
| If the model says it operated something after a command that was not understood, the answer is replaced (`server.py:CLAIM`) | Only the rules operate devices; confirming without doing is misleading |
| Transcription receives the names of devices and rooms, with orders to transcribe everything, word for word | "Luz do escritório" (office light) became "luz do hospital" (hospital light). With the list of names alone, "desliga o canal dois" (turn off channel two) became "Canal2": measured with 5 synthetic phrases at 3 noise levels |

🟢 `test_spoken_orders_and_no_false_claims`, `test_people_are_described_without_bureaucracy`, `test_several_people_are_named_by_place`.

## December 26, 2026 · Internet lookups

Origin: the user asked Domus to consult their own website, and it had no web access.

| Decision | Why |
|---|---|
| Gemini tools (`url_context` and `google_search`), in `web_access.py` | Google opens the page: Studio does not access addresses given by voice, nor the home network |
| Its own permission, off by default, in `web.json` | It may cost money; a new field in `settings.bin` would prevent going back a version |
| The model decides when to search | "What is 7 times 8" does not trigger a search |
| When off, a request about a website gets a fixed explanation | Before, the model made up an excuse |
| Dashboard only | Someone speaking through an Echo does not get the internet along with it |

🟢 `test_web.py` and a real lookup of the user's website. 🟡 Gemini only; Ollama does not browse. 🟡 Pages that require login do not open.

## December 26, 2026 · Commands without the full device name

Origin: a real case. "Liga a luz do meu escritório" ("Turn on the light in my office") was refused, because Home Assistant calls the device "Interruptor escritório Luz", with no room.

| Decision | Why |
|---|---|
| Without an exact name, the device that contains **all** the spoken words applies (`policy.py:fits`) | Home Assistant names are long |
| The place alone is not enough: "turn on the office" does not act | It does not say which device |
| "E", "and" and "y" count as words | "The light and channel 2" are two targets, and the command is refused |
| More than one possible: it asks, and the answer can be short ("the light") | No guessing |

The rule is the same in the dashboard and on terminals. 🟢 `test_long_names_from_home_assistant`, with simulated devices. State reading was checked on the real device;
🔴 real operation was left for the user to test.

## December 26, 2026 · Access that survives a reload

Origin: the dashboard asked for the `ADMIN_TOKEN` on every reload, and the person kept opening `studio/.env`.

- The token stays in `sessionStorage`: it is valid only in the tab. The CSP blocks outside scripts, which limits the risk. On a shared computer, use **Sign out**.
- The field accepts the whole `ADMIN_TOKEN=…` line and explains when it is wrong.

## December 26, 2026 · The speaker's language and names in memory

Origin: user request for Domus to answer people who speak English or Spanish.

| Decision | Why |
|---|---|
| Language detected by words exclusive to each one (`idiomas.detect`), without a model | Predictable, local and without another call |
| A short or doubtful phrase keeps the conversation's language | "Ok" must not switch the language |
| "Answer in English" applies until another request or until the conversation goes idle | Useful for people who want to practice |
| Only the answer changes; the screen follows the dashboard language | Switching the screen with every phrase is confusing |
| Enrolled names are removed from the memory sent when the speaker was not recognized | Another person was called by the previous one's name |

🟢 `test_languages.py` and `check_panel.py`. 🟡 Only three languages: in any other, it answers in the conversation's language. Alexa and Assist did not change.

## December 26, 2026 · Greeting in Home

Origin: user request to enroll face and voice right at the start and be greeted by name.

| Decision | Why |
|---|---|
| "Domus, it's me!" box in Home, in `web/meet.js` | Enrollment was hidden in Vision and Assistant |
| It tries the face; if that is not recognized, the voice | The face does not require the person to speak |
| When the dashboard opens, only with the box checked, and at most every 30 minutes | A webcam nobody asked for is intrusive; repeating on every reload is annoying |
| The name is spoken by the computer's voice, unless authorized in the enrollment | The Gemini voice would receive the name |
| With the name authorized, all speech uses the Gemini voice, including "who am I?" | User request: two voices in the same conversation are confusing |
| **Recognize by voice only** button | To test the voice without the face answering first |
| Female voice preferred (`ui.js:pickVoice`) | User request; Windows listed the male one first |
| The dashboard tests do not use the speakers | The test greeting was heard as if it were real |

🟢 `check_panel.py`. 🔴 Still to be tested with people. Without any click on the page, the browser blocks speech and the greeting appears only in writing.

## December 26, 2026 · Sound output and running in WSL

- **Sound output** in the dashboard, through `AudioContext.setSinkId`: Windows may have one default output and another for communications. 🟢 `check_panel.py`. 🔴 Not heard on a physical device.
- **A bridge to Ollama** instead of `OLLAMA_HOST=0.0.0.0`, which would open it to the home network.
- **Separate data in WSL**, so that a test does not change the Docker installation.

## December 25, 2026 · Three languages and first steps

Origin: user request so that other people can use the project, with the dashboard in Portuguese, English and Spanish.

| Decision | Why |
|---|---|
| Portuguese is the dictionary key (`web/i18n.js`), which also translates server messages | A single file for text; without a translation, Portuguese appears instead of a code |
| The browser language sets the screen on the first visit; choosing another also changes the answer and the voice | A single choice for the person |
| Commands in English and Spanish are converted to their Portuguese form (`idiomas.py`) before the rules | The same protections apply in all three languages |
| `INICIAR` opens the dashboard with the token after the `#` | Nobody has to find `.env`; that part of the address is not sent and is erased right away |
| Passwords generated inside Docker | No need to install Python |
| One field for Gemini, with separate authorization for photos | There used to be six settings; the key is only saved if Google accepts it |
| Alexa skill in Portuguese only | The other languages require their own models and tests |

**Verified:** `test_devices_in_english_and_spanish`, `test_first_setup_with_gemini` and `check_panel.py`, which looks for Portuguese on
every screen in the other languages. 🟡 The translations were not reviewed by native speakers.

## December 25, 2026 · Turning things on and off from the dashboard conversation

Origin: the user asked by voice to turn on the Sonoff light, and Domus had no such path in the dashboard.

| Decision | Why |
|---|---|
| Commands recognized by rules (`policy.py:panel`), before the model | The model and text in images never operate anything |
| Accepts indirect requests ("I want to turn on…", "can you turn on…"); "não", "como" and "quando" (no, how, when) never act | In real use, "quero ligar a luz" (I want to turn on the light) was not understood |
| Remembers the last device in the conversation and tells the model what was done | "Now turn it off" got lost; without context, it asks which device |
| Requires a device registered with an action and the general permission | Same criterion as the voice bridge |
| When there is no connection, the answer says what is missing | Before, the model improvised an answer |
| Sonoff through Home Assistant with SonoffLAN 3.13.3, pinned by SHA-256 | No firmware change and the device stays in Alexa; the code only contacts eWeLink |
| Separate Home Assistant, in `studio/casa`, only on `127.0.0.1` | Does not require the original project or privileged mode |

**Verified:** `test_panel_controls_registered_devices` and a real Home Assistant 2026.12.3 with a virtual switch. The Sonoff
login screen opens. **Pending** 🔴: a physical Sonoff, which depends on the user's login. It did not announce itself on the local network; access
should be through the eWeLink cloud.

## December 25, 2026 · Voice conversation with Gemini

Origin: user request for a presentation, with a webcam, the camera's microphone and a natural voice.

| Decision | Why |
|---|---|
| Turns: listen, transcribe, ask and speak | Uses the same routes and permissions; shows on screen what was understood |
| Silence detected in the browser | Nothing goes to Google while nobody is speaking |
| Microphone closed for recording while Domus speaks | It does not answer itself |
| Voice streamed in chunks | First sound in about 0.6 s; the whole answer took more than 4 s |
| `gemini-3.5-flash-lite` for transcription; the conversation model is chosen in the dashboard | Lite transcribes in about 1.5 s. The user's installation uses `gemini-3.6-flash`, by request |
| Minimal reasoning in Flash 3 models, only in conversation | With `gemini-3.6-flash`, it dropped from 2–4.5 s to about 1 s; `test_talk_thinks_less` |
| Prefers the microphone of the webcam in use | It is what the user expects; the list allows changing it |
| If the Gemini voice fails, the browser's takes over, with a notice | The answer is not lost |

**Verified:** `test_talk_speech_and_hearing`, `check_panel.py` and a conversation with the real Gemini, using synthetic speech and camera:
about 5 s between the end of the question and the spoken answer.

## December 24, 2026 · First use, Help and Alexa status

Origin: request for improvements and an Alexa guide. In the real test, a new installation failed because `gemma3:4b` was not
installed, and the message did not say so.

| Decision | Why |
|---|---|
| Home offers the installed models with vision, without switching by itself | The choice remains the user's |
| A specific error when the model is not installed | "Returned 404" gives no guidance |
| Help screen with phrases, checked steps and a copy of the skill model | The user does not need to open files |
| The agent reports its state to Studio | The dashboard cannot reach the agent's container |
| "Alexa website" only appears in Diagnostics after the first report | People who do not use Alexa do not see a false failure |
| `INICIAR.ps1` and `iniciar.sh` start the agent if `RELAY_URL` is set | Avoids forgetting the second Compose file |
| The webcam requests 1280×720 | 640×480 lost detail; the camera may deliver less |

**Verified:** `test_missing_model_is_explained`, `test_relay_state_and_alexa_steps`, `check_panel.py` and a
[test with a real camera and model](../voice-1.1/VALIDACAO.md#camera-and-alexa-chain-with-a-real-model). 🟡 The start scripts
were only checked for syntax.

## December 24, 2026 · Studio 1.1

Origin: request to implement 1.1. Verified effect in [VALIDACAO.md](../voice-1.1/VALIDACAO.md).

| Decision | Why |
|---|---|
| Separate modules only for configuration, storage, policy and tasks | `server.py` remains the entry point and the 1.0 tests stay valid |
| v2 on its own route, alongside v1 | The Lambda in use does not need to change on the same day |
| Route, camera and action by rules, without a model | Predictable and immune to text in images |
| Terminal identified by its origin, not by the name sent | A name can be copied; the origin comes from Home Assistant or the Lambda |
| Separate and optional `ASSIST_TOKEN` | The Lambda's credential does not speak for a satellite; old installations keep working |
| v1 accepts local questions until the first Echo is registered | The update does not cut off people who already use the skill |
| Repeated query with the same `request_id` | No need for another route, and no double capture |
| State in RAM, without Redis | There is a single process; images are not stored |
| `think: false` in Ollama | Reasoning used up the limit and the answer came back empty |
| Component response without streaming | The bridge only produces final text |
| Home Assistant network in an optional `compose.ha.yaml` | People who do not use Home Assistant do not need the network |
| Skill phrases without "entrada" (entrance) | The camera may not see the entrance |

**Independent review**
- Vision through v1 now requires a registered terminal, and deleting the last Echo does not reopen access (`alexa_registered`).
- A place that is mentioned but unknown is refused. Words such as "casa", "mesa" and "frente" (home, table, front) do not count as a room (`policy.py:NOT_PLACE`).
- A simulated terminal cannot reach real cameras or devices.

**Fixed during testing:** an origin that was already registered still appeared as pending in the dashboard (`server.py:unknown`).

**Pending:** 🔴 items in [limitacoes.md](limitacoes.md).
