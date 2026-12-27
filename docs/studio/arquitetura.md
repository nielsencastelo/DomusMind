# Architecture

| File | Role |
|---|---|
| `studio/server.py` | Entry point. Two FastAPI apps running in the same process: `app` (dashboard) and `voice` (bridge) |
| `studio/models.py` | Configuration, cameras, terminals, and entities, with validation |
| `studio/store.py` | Encrypted `settings.bin`, atomic writing, and migration from version 1.0 |
| `studio/policy.py` | Route selection, camera, and target selection via rules; no network, no model |
| `studio/idiomas.py` | Commands and device responses in English and Spanish |
| `studio/web/i18n.js` | Dashboard texts in three languages |
| `studio/tasks.py` | v2 in-memory tasks: repetition, limits, expiration, and cancellation |
| `studio/recall.py`, `bank.py`, `meaning.py` | [Memory](../lembrar/README.md): rules, PostgreSQL, and sense search |
| `studio/web/` | Dashboard without build step |
| `studio/testkit.py` | Simulated network, camera, and Ollama for testing |
| `custom_components/domusmind/` | Conversation agent for Home Assistant; v2 client |
| `studio/integrations/` | Lambda, skill model, and YAML alternative; uses v1 |

## Request in v2

1. `adapter` verifies the token and identifies the caller.
2. `find_terminal` checks the origin against the enrollment record.
3. `tasks.Jobs` detects repetition or creates the task.
4. `policy.decide` selects among: asking, consulting camera, reading state, acting, or refusing.
5. Only then does `respond` capture input, invoke the model, or communicate with Home Assistant.

`POST /relay` on the bridge receives the agent's state from Alexa. `GET /alexa/setup` on the dashboard combines steps for the Help screen.

All HTTP outputs pass through `server.py:request`, which applies strict local mode.

## Configuration

`.env`: `ADMIN_TOKEN`, `VOICE_TOKEN`, `STORAGE_KEY`, `ASSIST_TOKEN` (optional), `OLLAMA_URL`, `DOMUS_URL`, `HA_URL`, and `DB_PASSWORD`. The rest is encrypted in the volume and edited via the dashboard. `compose.ha.yaml` adds the Home Assistant network.

## Run in WSL, without Docker

For testing. In PowerShell, at the root: `.\RODAR-WSL.ps1`. To stop: `.\RODAR-WSL.ps1 -Parar`. Requires Python on Windows.

| Component | Role |
|---|---|
| `scripts/studio_wsl.sh` | Starts Studio in WSL using keys from `studio/.env` |
| `scripts/ponte_wsl.py` | Connects WSL to Ollama, which only listens on `127.0.0.1` from Windows. Runs only on the WSL internal network |

- Memory uses the Docker container `db` on port 5433, the same in both modes. Without Docker, Studio starts without memory.
- Other data resides in `~/.local/share/domusmind` in WSL, separate from Docker data. Configurations and enrollments do not transfer between environments.
- Logs are stored in `%LOCALAPPDATA%\DomusMind`. The Docker and WSL Studio instances use the same port—run only one at a time.
- Use `http://127.0.0.1:8787`. With `localhost`, Windows attempts IPv6 first and each access may take up to 2 seconds.
