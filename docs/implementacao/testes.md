# Local Demonstration and Panel Validation

## Preparation on Windows with WSL2

Python Environments: [VALIDACAO](../voice-1.1/VALIDACAO.md). On Windows, use Chrome and Python 3.11 with Playwright and the Studio dependencies. The tests simulate the camera and voice input.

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

No scenario was executed with actual home service or device.

## Pending Physical Tests

Use only an authorized test environment and simulated devices for any action. Record versions, model, hardware, and network. Perform three warm-up cycles followed by 20 repetitions per path. Time from end of speech to start of sound and note median, p95, errors, RAM, and if available, VRAM with voice and vision simultaneously.

- **Conventional Alexa** depends on Amazon's internet. In a test skill, validate invocation and a reading question. Confirm the provider. Interrupt the response and test network unavailability only on the test network. Verify recovery without repeating commands.
- **Local Assist** requires a terminal already configured with local speech recognition, model, and synthesis. Check microphone, speaker, and interruption. Repeat without internet access and confirm the provider. Revoke only the disposable terminal and confirm refusal of a new question and absence of history.
- **Interruption and noise** — Speak during a response and test with TV on. Silence must not generate a command.
- **Voices** — Register two people who have authorized, preferably relatives. Test at close range, far distance, with TV on, and with a recording playing on a mobile device.
- **Faces** — Use people who have authorized, in good and poor lighting. Never authorize an action based on face recognition.
