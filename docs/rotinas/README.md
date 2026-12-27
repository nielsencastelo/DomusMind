# Routines: Domus keeps watch and alerts you

Ask out loud and Domus saves the routine, which you can edit on the **Routines** screen. It works for cameras and schedules.

Authority: tests > code > documentation.

| Document | Purpose |
|--------|--------|
| [nao-quebrar.md](nao-quebrar.md) | **Read before making changes** |
| [decisoes.md](decisoes.md) | Design rationale, measurements, and limits |
| [../studio/cameras.md](../studio/cameras.md) | Connect IP cameras, including Yoosee |

| Code | Role |
|-----|------|
| `studio/routines.py` | Routine model, speech interpretation, schedules, and tracking of people (`Presence`) |
| `studio/people.py` | Person detector, on the processor |
| `studio/server.py` | `routine_request` (conversation), `look` and `poll` (cameras), `fire` and `tell` (actions), routes `/routines`, `/watch`, `/alerts` |
| `studio/web/routines.js`, `tick.js` | Screen, USB cameras, alarm |
| `studio/test_routines.py`, `tests/bench/routines_real.py`, `bench_people.py` | Simulated tests, conversation with the real Gemini, detector |

## Speak

| Say | What happens |
|----|-------------|
| "Keep an eye on the camera and, if someone leaves, call me" | Saves, turns on the camera, and repeats what it understood |
| "…if my father leaves, call me" | Needs his face enrolled; without it, the routine applies to anyone, and Domus says so |
| "Notify me if someone appears in the kitchen between 10 PM and 6 AM" | Only that camera, only during that period |
| "Notify me if you see me without glasses", "notify me if the stove is on" | Checks the scene every 15 seconds and notifies when it becomes true. "Change to 10 seconds" adjusts the interval between 5 seconds and 1 hour |
| "Turn off the office light every day at 10 PM" | Saves immediately |
| "Remind me to take my medicine tomorrow at 8 AM" | Speaks the reminder once |
| "Change to 11:30", "pause this one", "delete this one", "delete the first one" | Edits, pauses, or deletes immediately |
| "Delete all" | Asks for a yes |
| "Undo" | Restores what was just deleted |
| "Create a routine", "what are my routines?" | Shows the list in the conversation |

After each request, the list appears in the conversation, with **Edit**, **Pause**, **Delete routine**, and **New routine**.

## Multiple Cameras

- In **Routines → Cameras on this computer → Show cameras**, select up to four USB cameras and assign a name to each.
- IP cameras registered in **Vision** are automatically included.
- Domus combines what all cameras see: moving from the living room to the kitchen is not considered leaving.
- It looks more often where there are people. The alert says which camera last saw the person.

## The alert

It calls out loud and on screen every 12 seconds, for up to 5 minutes, until someone clicks **I'm on my way**.
For your phone: install the Home Assistant app, sign in to your account, and select the device under **Phone alerts**.

## Limits

- **This is an aid, not security or health equipment.** The camera, network, or browser may fail.
- It cannot tell who is elderly just by looking. It recognizes people who authorized the enrollment of their face.
- USB cameras depend on the tab being open. IP cameras do not.
- Ask for the consent of anyone who will be seen. Images are analyzed on this computer and discarded: only the last one from each camera stays in memory.
- **Exception:** a routine that watches for something sends an image to the vision model each time it looks, every 15 seconds if you don't specify another interval. With Gemini, it goes to Google and uses your key's quota; in local mode, it does not leave the computer.
- To understand the request, your **speech** goes to the selected model, as in the rest of the conversation.

**Status on December 26, 2026:** 🟢 simulated tests, screen in Chrome with two fake webcams, and 60 of 60 conversations with the real Gemini (30 different ones, twice).
🟡 Interpretation with context was not measured on the local model (Ollama).
🔴 Still to be tested with real people and cameras, and the alert on a phone.
