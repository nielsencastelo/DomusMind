# Architecture

| File | Role |
|---|---|
| `studio/server.py` | Entry point. Two FastAPI apps running in the same process: `app` (dashboard) and `voice` (bridge) |
| `studio/models.py` | Configuration, cameras, terminals, and entities, with validation |
| `studio/store.py` | Encrypted configuration, atomic writing, and migration from version 1.0 |
| `studio/drawers.py`, `seed.py` | [Registrations in PostgreSQL](banco.md) and the starting point in `.env` |
| `studio/yoosee.py` | Local bridge for Yoosee cameras |
| `studio/policy.py` | Chooses the route, camera, and target by rules; no network and no model |
| `studio/idiomas.py` | Commands and responses about devices in English and Spanish |
| `studio/web/i18n.js` | Dashboard texts in three languages |
| `studio/tasks.py` | v2 tasks in RAM: repetition, limits, expiration, and cancellation |
| `studio/recall.py`, `bank.py`, `meaning.py` | [Memory](../lembrar/README.md): rules, PostgreSQL, and search by meaning |
| `studio/web/` | Dashboard without build step. `dialog.js` has the windows and the "⋯" menu |
| `studio/testkit.py` | Simulated network, camera, and Ollama for testing |
| `custom_components/domusmind/` | Conversation agent for Home Assistant; v2 client |
| `studio/integrations/` | Lambda, skill model, and alternative YAML; they use v1 |

## Request in v2

1. `adapter` verifies the token and identifies the caller.
2. `find_terminal` checks the origin against the registration.
3. `tasks.Jobs` detects repetition or creates the task.
4. `policy.decide` chooses among asking, using a camera, reading state, acting, or refusing.
5. Only then does `respond` capture an image, call the model, or talk to Home Assistant.

`POST /relay`, on the bridge, receives the state of the Alexa agent. `GET /alexa/setup`, on the dashboard, gathers the steps for the Help screen.

All outbound HTTP goes through `server.py:request`, which applies strict local mode.

## Configuration

`.env`: `ADMIN_TOKEN`, `VOICE_TOKEN`, `STORAGE_KEY`, `ASSIST_TOKEN` (optional), `OLLAMA_URL`, `DOMUS_URL`, `HA_URL`, and `DB_PASSWORD`. Cameras and a Gemini key are optional there. The rest is encrypted in [PostgreSQL](banco.md) and edited via the dashboard. `compose.ha.yaml` adds the Home Assistant network.

## Run in WSL, without Docker

For testing. In PowerShell, at the root: `.\RODAR-WSL.ps1`. To stop: `.\RODAR-WSL.ps1 -Parar`. Requires Python on Windows.

| Component | Role |
|---|---|
| `scripts/studio_wsl.sh` | Starts Studio in WSL using keys from `studio/.env` |
| `scripts/ponte_wsl.py` | Gives WSL access to Ollama, which only listens on Windows' `127.0.0.1`. Opens only on the WSL internal network |

- Memory uses the Docker container `db` on port 5433, the same in both modes. Without it, Studio does not start.
- Settings and enrollments live in the same database, so both modes share them. 🔴 The Docker mode has not been run since version 1.5.0.
- Logs are stored in `%LOCALAPPDATA%\DomusMind`. The Docker and WSL Studio instances use the same port—run only one at a time.
- Use `http://127.0.0.1:8787`. With `localhost`, Windows tries IPv6 first and each access may take 2 seconds.
