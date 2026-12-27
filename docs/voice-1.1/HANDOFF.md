# DomusMind Studio 1.1 handoff

Revision of December 24, 2026. Base 1.0 at `68876a4`, implementation at `5cd004a`,
part of the fixes at `da393ce`, and local changes from the final review.
The `VERSION` file in the root identifies the original backend. The Studio health endpoint reports 1.1.0.

## Verification on the Precision

In the root of the development copy, run `bash tests/isolated_wsl.sh` in WSL.
In PowerShell, run `python -B tests/docker_studio.py` with Docker Desktop already running.
In the extracted copy, point to the Git base as described in [VALIDACAO.md](VALIDACAO.md).
The suite of 95 tests includes the 11 original tests, 13 for Home Assistant, 14 for KingHost and 9 for the backend.
The dashboard was checked at 1280 and 390 px. A real USB webcam was tested. Nothing was published, nothing was sent to Gemini, and no other devices were tested.

| Document | Content |
|---|---|
| [BASELINE.md](BASELINE.md) | State before the changes |
| [CONTRATO_V2.md](CONTRATO_V2.md) | Voice bridge: fields, states, codes and repeats |
| [REUSO.md](REUSO.md) | Reuse inventory and upstream revision read |
| [VALIDACAO.md](VALIDACAO.md) | T01–T16, measurements and pending items |
| [INSTALACAO_HA.md](INSTALACAO_HA.md), [ALEXA.md](ALEXA.md), [ROLLBACK.md](ROLLBACK.md) | User guides |
| [Invariants](../studio/nao-quebrar.md), [decisions](../studio/decisoes.md), [limitations](../studio/limitacoes.md) | Before editing the Studio |

Upstream revision read: `b4016c4371298fbbaeee1867ddc8322161757c41`. Two tests were adapted, under license; no C code was imported.

## Changes

| Phase | Files | Result |
|---|---|---|
| F1 | `studio/server.py`; new `models.py`, `store.py`, `policy.py`, `tasks.py` | v2, registrations, migration with backup, strict local mode |
| F1 | `studio/Dockerfile`, `.dockerignore`, `setup_studio.py` | include the new modules; `ASSIST_TOKEN` only in a new `.env` |
| F2 | `custom_components/domusmind/`, `studio/compose.ha.yaml` | Assist agent, configuration through the UI, optional network |
| F3 | `studio/server.py`; `backend/app/{agents/orchestrator,api/v1/chat,api/v1/vision,repositories/room_repo,services/vision_service}.py` | queries without actions; a nonexistent camera returns an error. |
| F4 | `studio/integrations/{lambda_function.py,pt-BR.json,ha-automation.yaml}` | no redirects, errors without secrets, phrases without a room, terminal taken from `device_id` |
| F5 | `studio/web/{index.html,ui.js,style.css}` | Home, Terminals, Assistant, Vision, Automation and Diagnostics |
| F6 | `studio/test_{policy,store,v2,lambda}.py`, `studio/testkit.py`, `tests/`, `backend/tests/` | tests and measurements |
| Alexa | `kinghost/`, `studio/relay_agent.py`, `studio/compose.kinghost.yaml`, `tests/kinghost/` | your own site instead of Lambda and a tunnel; [guide](../kinghost/README.md) |
| Help | `studio/web/`, `studio/server.py`, `studio/relay_agent.py`, `INICIAR.ps1`, `iniciar.sh`, `docs/alexa/` | first use, Help screen, agent status and [Alexa guide](../alexa/README.md) |
| Texts | `README.md`, `scripts/empacotar.py`, `LEIA_PRIMEIRO.md`, `studio/VOZ.md`, `docs/`, `integrations/echo_dot_assist/upstream.lock.json` | |

`studio/test_studio.py` was not changed.

## Review fixes

- The bridge checks the satellite origin, the response identifier, late cancellations
  and Lambda resends. A full queue preserves recent IDs.
- Actions use the full target. Changing the subject during a clarification does not run the previous command.
  Simulated terminals are restricted to conversation and the synthetic camera.
- Before the first registration, v1 accepts local text. Vision requires a registered terminal.
  Deleting the last Echo does not reopen access. When updating, configure a separate `ASSIST_TOKEN`
  to keep the v2 agent apart from Lambda. The v1 YAML still shares `VOICE_TOKEN`.
- The migration preserves the previous backup and updates the rollback copy. The dashboard discards the frame
  when switching cameras. All six sections are visible on a phone.
- The Dockerfile includes the skill's pt-BR model. The Bash scripts use LF. The distribution contains
  the notebooks without outputs, attachments or personal metadata, and the dashboard screenshot is synthetic.
- The 14 public files in `upstream.lock.json` were checked by SHA-256 at the revision indicated.

## What depends on the real environment

Publish the site on KingHost and test with the real Amazon service. Validate Whisper and Piper, playback on the satellite, Hikvision, the skill on the authorized Echo,
one light and one Sonoff routine. Real Gemini use depends on cost and privacy authorization.
No firmware was changed. The dashboard must use an installed model with vision support.
The external blocking used in the tests does not configure the installation's firewall.
