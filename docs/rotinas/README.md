# Routines: Camera alerts and schedules

Ask Domus to watch a camera or schedule an action. You can edit saved requests on the **Routines** screen.

Authority: tests > code > documentation.

| Document | Purpose |
|--------|--------|
| [nao-quebrar.md](nao-quebrar.md) | **Read before making changes** |
| [decisoes.md](decisoes.md) | Why it works, measurements, and limits |
| [../studio/cameras.md](../studio/cameras.md) | Turn on IP cameras, including Yoosee |

| Code | Role |
|-----|------|
| `studio/routines.py` | Routine model, speech interpretation, time scheduling, and person presence tracking (`Presence`) |
| `studio/people.py` | Person detection, on the processor |
| `studio/server.py` | `routine_request` (conversation), `look` and `poll` (cameras), `fire` and `tell` (actions), routes `/routines`, `/watch`, `/alerts` |
| `studio/web/routines.js`, `tick.js` | Screen interface, USB cameras, alarm |
| `studio/test_routines.py`, `tests/bench/routines_real.py`, `bench_people.py` | Simulated tests, real conversation with Gemini, person detector |

## Speak

| Say | What happens |
|----|-------------|
| "Stay alert on the camera and notify me if someone leaves" | Saves, turns on the camera, and repeats what it understood |
| "…if my father leaves, notify me" | Enroll his face first. Otherwise, Domus explains that the routine will apply to anyone |
| "Notify me if someone appears in the kitchen between 10 PM and 6 AM" | Only that camera, only during that period |
| "Notify me if you see me without glasses", "notify me if the stove is on" | Checks the scene every 15 seconds and notifies when it becomes true. "Change to 10 seconds" adjusts the interval between 5 seconds and 1 hour |
| "Turn off the office light every night at 10 PM" | Saves the routine immediately |
| "Remind me to take my medicine tomorrow at 8 AM" | Delivers the reminder once |
| "Change to 11:30", "pause this", "delete this", "delete the first" | Edits, pauses, or deletes immediately |
| "Delete all routines" | Asks for confirmation |
| "Undo" | Restores what was just deleted |
| "Create a routine", "what are my routines?" | Displays the list during conversation |

After each request, the list appears in the conversation with **Edit**, **Pause**, **Delete Routine**, and **New Routine** options.

## Multiple Cameras

- In **Routines → Cameras on this computer → Show cameras**, select up to four USB cameras and assign a name to each.
- IP cameras registered in **Vision** are automatically included.
- Domus combines what all cameras see: moving from the living room to the kitchen is not considered leaving.
- It checks more frequently where people are present. The notification specifies which camera last saw the person.

## Notification

It speaks aloud and displays on screen every 12 seconds, for up to 5 minutes, until someone clicks **I'm on my way**.
For mobile: install the Home Assistant app, log in to your account, and select the device under **Cell Phone Alert**.

## Limits

- **This is a helper, not a security or health device.** Cameras, network, or browser may fail.
- It cannot identify elderly people just by looking. It only recognizes individuals who authorized face registration.
- USB camera depends on the open tab. IP camera does not.
- Request consent from anyone who will be seen. Images are processed on this computer and discarded—only the last image from each camera is stored.
- **Exception:** A routine that views something sends an image to the vision model every time it looks, every 15 seconds if you don't specify otherwise. With Gemini, it goes to Google and uses your API quota; in local mode, it does not leave the device.
- To understand your request, the **speech** goes to the selected model, just like in other conversations.
