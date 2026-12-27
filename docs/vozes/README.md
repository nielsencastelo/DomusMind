# Voices: enrollment and speaker recognition

Domus learns the voices of people who consent and addresses them by name in the Studio conversation. **Experimental.** Recognition runs on this computer.

Authority: tests > code > documentation.

| Document | Purpose |
|---------|--------|
| [nao-quebrar.md](nao-quebrar.md) | **Read before making changes** |
| [decisoes.md](decisoes.md) | Design rationale, measurements, and open issues |
| [../implementacao/contrato.md](../implementacao/contrato.md) | Routes and errors |

| Code | Role |
|-----|------|
| `studio/speakers.py` | Engine, limits, phrases, and responses. Reuses the enrollment logic from `faces.py` |
| `studio/server.py` | Routes `/speakers…`; `who_talks` in `/listen`; `panel_voice` and `by_voice` in `/ask` |
| `studio/web/speakers.js` | **Voices** screen, under Assistant |
| `studio/test_speakers.py` | Tests with a simulated engine |
| `tests/bench/bench_speakers.py`, `bench_short.py`, `speakers_real.py` | Measurement with the real model and public speech in Portuguese |

**Status on December 25, 2026:** server and screen ready. 🔴 The Docker build and the test with people at the microphone are still pending.

## Usage

1. In **Assistant → Voices**, enable **Recognize voices locally**.
2. **Add voice**: enter the name, consent, and read three sentences. Or say "register my voice", which only opens the screen.
3. **Test my voice** checks it without using the internet.
4. In the voice conversation, ask "who is speaking?" or "who am I?".

- Speak for at least one and a half seconds. For shorter questions, it asks for a longer sentence.
- The voice conversation already sends audio to Google for transcription, and that has not changed. Enrollment and recognition do not send anything.
- The name only goes to Gemini with this screen's own authorization.
- **Obey only registered voices** (on): others can chat, but cannot use devices, cameras, the internet, routines, or memory. What is typed in the dashboard still works.
- Works only in the dashboard. Alexa and Assist do not recognize who is speaking.

**Model:** Docker downloads the model during the build. Outside Docker, run `pip install -r requirements.txt` and `python speakers.py` in `studio/`: 28 MB, with SHA-256 verified.

**Data:** `speakers.bin`, stored in the same volume as `settings.bin` and using the same `STORAGE_KEY`. Stores names, signatures, and dates; never recordings.
Earlier versions ignore this file. Delete the voices before going back to an earlier version if you don't want to keep them.
