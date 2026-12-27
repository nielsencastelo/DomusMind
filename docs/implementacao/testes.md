# Local Demonstration and Dashboard Validation

## Preparation on Windows with WSL2

Python environments: [VALIDACAO](../voice-1.1/VALIDACAO.md). On Windows, use Chrome and Python 3.11 with Playwright and the Studio dependencies. The tests simulate the camera and voice input.

```powershell
# Choose desktop or celular and telas, rotinas or pessoas. The suites can run concurrently.
python -B tests/panel/check_panel.py "$env:TEMP\dm-painel" desktop telas
python -B tests/panel/check_house.py "$env:TEMP\dm-casa"
```

In WSL:

```bash
export DM_BASE_REPO=/mnt/d/Projetos/DomusMind
```

## Results

On December 25, 2026, Windows 11 with WSL2, all data synthetic:

| Command | Result |
|--------|--------|
| `tests/run_wsl.sh` | 17 of 17 suites |
| `tests/panel/check_panel.py` | passed |

### Required Scenarios

| Scenario | Evidence | Type |
|--------|---------|------|
| Memory corrected or deleted | `test_correct_and_forget_leave_no_trace` | simulated integration |
| Faces: off, unknown, unauthorized, deleted, Gemini, and action | `studio/test_faces.py` | simulated engine; real models in [faces](../rostos/decisoes.md) |
| Voices: off, unknown, unauthorized, deleted, Gemini, and action | `studio/test_speakers.py` | simulated engine; real model in [voices](../vozes/decisoes.md) |

No scenario was run with a real service or device from the home.

## Pending Physical Tests

Use only an authorized test environment and simulated devices for any action. Record versions, model, hardware, and network. Do three warm-up runs and then 20 repetitions per path. Time from the end of speech to the start of sound and note median, p95, errors, RAM, and, if available, VRAM with voice and vision running simultaneously.

- **Conventional Alexa** depends on Amazon over the internet. In a test skill, validate invocation and a read-only question. Confirm the provider. Interrupt the response, and test loss of connection only on the test network. Verify recovery without repeating commands.
- **Local Assist** requires a terminal already configured with local speech recognition, model, and synthesis. Check microphone, speaker, and interruption. Repeat without internet access and confirm the provider. Revoke only the disposable terminal and confirm that a new question is refused and that there is no history.
- **Interruption and noise** — Speak during the response and test with the TV on. Silence must not generate a command.
- **Voices** — Enroll two people who consented, preferably relatives. Test up close, from a distance, with the TV on, and with a recording played on a phone.
- **Faces** — With people who consented, in good and poor lighting. Never authorize an action based on a face.
