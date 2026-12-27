# Voices: voice enrollment and recognition

Domus learns the voice of the authorized user and refers to that person by name during Studio conversations. **Experimental.** Voice recognition runs on this computer.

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
| `studio/web/speakers.js` | The **Voices** screen in the Assistant |
| `studio/test_speakers.py` | Tests with a simulated engine |
| `tests/bench/bench_speakers.py`, `bench_short.py`, `speakers_real.py` | Benchmarking with the real model and public Portuguese speech |

## Usage

1. In **Assistant → Voices**, enable **Recognize voices locally**.
2. **Enroll your voice**: enter your name, authorize, and read three phrases. Alternatively, say "enroll my voice", which only opens the screen.
3. **Test your voice** to verify without using the internet.
4. During voice-based conversations, ask "who is speaking?" or "who am I?"

- Speak for at least one and a half seconds. For shorter questions, it requests a longer phrase.
- Voice conversations already send audio to Google for transcription—this has not changed. Enrollment and recognition do not transmit any data.
- The name is only sent to Gemini with explicit authorization from this screen.
- **Only respond to enrolled voices** (enabled): other users can chat, but cannot control devices, cameras, internet, routines, or memory. Text input in the panel remains valid.
- Works only in the panel. Alexa and Assist do not recognize who is speaking.

**Model:** Docker downloads the model during the build. Outside Docker, run `pip install -r requirements.txt` and `python speakers.py` in `studio/`: 28 MB, with SHA-256 verified.

**Data:** `speakers.bin`, stored in the same volume as `settings.bin` and using the same `STORAGE_KEY`. Stores name, signatures, and timestamps; never records audio.
Previous versions ignore this file. Delete your voice entries before returning to an older version, if you don't want to retain them.
