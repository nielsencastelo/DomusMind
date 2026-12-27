# Decisions

## December 27, 2026 · 1.3.0 · A stopped camera is not an alarm

Origin: real use. Two cameras that were off the network each triggered the alarm that repeats every 12 s for up to 5 minutes, in every open window.

| Situation | Before | Now |
|---|---|---|
| A working camera stopped | repeated alarm | written and spoken once, if it happened less than 1 minute ago and there is no conversation or alarm |
| A camera that never opened | "I lost the camera", with an alarm | only in the alert list; spoken once if a routine mentions it by name |
| Dashboard open in several windows | all of them spoke | only the last one the person clicked speaks; acknowledging in one ends the alarm in the others |

The insistent alarm remains for what the routine watches, such as someone leaving. The phone still receives the alert about a stopped camera.
🟢 `test_camera_that_never_opened_is_not_shouted`, `check_panel.py`. 🟡 Choosing a single window has no automated test.

## December 27, 2026 · 1.2.0 · Things that pass quickly and animals

Origin: user requests, such as alerting when a cat passes by or when a relative leaves.

| Decision | Why |
|---|---|
| For things that pass quickly, the server compares frames and looks as soon as something moves | A cat crosses the scene between two looks 15 s apart |
| In that case, the second confirmation uses the same photo, with the conversation model | By the next photo it is already gone |
| A still scene after a "no" waits up to 60 s | Fewer images sent and lower cost |
| Whatever reads the request first says whether it is only a person's presence or a scene | "Dog in the kitchen" became "anyone in the kitchen" |
| Relative without an enrolled face: the routine applies to anyone, and the answer says so | Do not pretend to recognize them |

**Measurement** with Gemini: 38 of 38 conversations; the six hardest, 30 of 30 in five repetitions.
🟢 `test_what_passes_quickly_is_caught_at_once`, `test_quiet_scene_waits`. 🔴 Still to be checked with real animals and cameras.

## December 27, 2026 · The action is checked by its result

Origin: real use. The routine "the person **takes off** their glasses" looked every 5 seconds and never alerted. Domus sees one still photo at a time: the model described
"man without glasses" and answered "no", because it did not see the movement. In the conversation, it also made up reasons.

| Decision | Why |
|---|---|
| Before looking, the sentence becomes something a photo can confirm: "opens the window" becomes "the window is open" | Improving the question to the vision model alone did not solve it |
| The conversion happens when looking, once per sentence | It also fixes routines already saved and those written by hand |
| The request reader already stores the state, not the action | The spoken answer shows what will be looked for |
| "Someone opens the fridge" means seeing something, not "someone appeared" | It would alert for anyone passing by |
| The conversation and the routine card show the last look: time, camera, what it saw, and the conclusion | You can tell why it did not alert; the model is forbidden to guess |
| If only vision is local, what it saw does not go to the conversation's Gemini | Privacy |

**Measurement** with 12 generated images of fictional people and 14 sentences, `gemini-3.5-flash-lite`:

| | Should alert | Should not |
|---|---|---|
| Before | 20 of 32 | 38 of 38 |
| With only the improved question | 28 of 32 | 38 of 38 |
| With the conversion | 48 of 48 | 57 of 57 |

- An empty room does not count as "the person is without…": there were 9 false alarms in 64, with another camera also watching; now there are 0.
- If the result is already true when the routine is turned on, it alerts right away. 🟡 A gesture that leaves no result, such as a quick wave, can still slip between two looks.

🟢 `test_an_action_is_checked_by_its_result`; the complete case, with generated images and the real Gemini, alerted on the second look. 🔴 Still to be confirmed with the user's camera.

## December 26, 2026 · Autonomous, with context and a list in the conversation

Origin: the user asked for it to create routines on its own, understand the whole conversation, and show the list. In the history, a requested
routine was never saved: he said only "Domus", the draft disappeared, and the model later claimed "adjusted to 10 seconds".

| Decision | Why |
|---|---|
| **Changes** the "yes" before watching: a direct request creates it immediately, and the answer says what was turned on and where the images go | The request is already the order; the question is only for someone thinking out loud |
| The reader receives the last 5 utterances, the routines, the last one discussed, and the draft | Before, it saw an isolated sentence |
| `talk` intent: a question about the routine goes to the conversation model, with the true state | "Isn't 15 seconds a lot?" needs an answer, not an edit |
| For 4 utterances after discussing routines, every utterance goes through the reader | "Adjust to 10 seconds" has no word that suggests a routine. It costs about 1 second |
| The examples from the user's case were removed from the prompt | An example identical to the request hides whether it understands |
| Interval between looks per routine (`every`, 5 to 3600 seconds) | His request |
| An unknown face does not block: it applies to anyone, and it says so | Fewer questions; if other faces are enrolled, it still asks who it is |
| Requesting the same routine again updates the existing one | No duplicates |
| "Who" is ignored if the scene does not describe a person | "There is a box at the door" became an alert about the person who asked |

**Measurements:** `routines_real.py`, with requests outside the prompt and the conversation that failed: 60 of 60. The first rounds gave 28 of 30, and led to
the creation order, the "who" rule, and answering in the language of the utterance.

## December 26, 2026 · A routine that sees something in the image

Origin: the user asked "if you see me without glasses, let me know", and Domus only knew about schedules, leaving, and appearing.

| Decision | Why |
|---|---|
| Third event, `sees`, with the sentence describing what to see (`what`), answered with yes, no, or unsure | Works for anything, without training a detector for each one |
| The chosen vision model is the judge, every 15 seconds (`CHECK`) | One query per image would cost seven times more |
| Two consecutive "yes" answers, the second 4 seconds later | A single one may be a mistake |
| Alerts once and only repeats after it stops being true | "Every time" does not mean every 15 seconds |
| If it is about an enrolled person, it only looks when it recognizes the face; with more people present, it sends only that person's crop | Do not judge someone else, and send less of the image |
| With Gemini, the image leaves the computer, and the request for a "yes" says so | It is the only routine that does this |
| "Let me know" here is one sentence; "call me" or danger is the insistent alarm | Ringing for 5 minutes because of glasses would be too much |

**Measurements:** `routines_real.py` 14 of 14 conversations; `scene_real.py` 12 of 12 public photos, with and without glasses.
🟡 Portrait photos are easier than a room. Rimless lenses, reflections, or a distant face can mislead it or result in "unsure".

## December 26, 2026 · Routines by voice, multiple cameras, and multiple microphones

Origin: user request. "Keep an eye on the camera and, if an elderly person or my father leaves, call me", all by speaking and editable.

| Decision | Why |
|---|---|
| The model only turns speech into a routine with a fixed format; the server does the watching and executing | It does not depend on the model or spend calls while watching |
| YOLOX-S detector on the processor, Apache-2.0 | No cost per image, and the graphics card stays free |
| The face gives the name, the body keeps the tracking | People turn their backs |
| 20 seconds without seeing the person before alerting, adjustable from 5 to 600 | Avoids an alarm for one step out of frame |
| USB camera through the browser, with the clock in a `Worker` | WSL cannot access the webcam, and a hidden tab delays timers |
| Phone through Home Assistant | It is already the home's bridge; it does not create another account |
| All fields in the format are required | With `start` and `end` optional, "between ten at night and six in the morning" disappeared in 4 of 6 attempts; afterwards, 24 of 24 were correct |
| The model does not say it deleted or changed a routine | It said "Routine deleted" without deleting it |
| The format does not use an empty option | Gemini returned error 400, and only the test with the real model showed it |

**Measurements:** people found in 240 of 240 scenes composed from public photos, none in 20 noise images, about 100 ms per image.
Conversations with the real Gemini and a simulated home: 10 of 10. The request is read in about 1 second.
🟡 Composed scenes are easier than a real room that is dark or has furniture in the way.

**Microphones:** see [../studio/conversa.md](../studio/conversa.md). **Yoosee:** see [../studio/cameras.md](../studio/cameras.md).
