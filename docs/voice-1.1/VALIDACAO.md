# Validation of 1.1

Run on December 24, 2026 on the Precision itself. Cameras, home, terminals and Gemini were simulated,
except in the section [Camera and Alexa chain with a real model](#camera-and-alexa-chain-with-a-real-model).

| Label | Environment |
|---|---|
| WSL | Ubuntu 24.04; Python 3.12.3 (Studio and backend) and 3.14.11 (Home Assistant 2026.10.4) |
| Windows | Windows 11, Chrome installed, Python 3.11 for the dashboard in the review, RTX A2000 12 GB |

## Commands

| Command | Environment | Final result |
|---|---|---|
| `bash tests/run_wsl.sh` | WSL | 95 of 95. Original Studio 11, policy 9, migration 3, v2 32, Lambda 4, Home Assistant 13, KingHost 14, backend 9 |
| `bash tests/upgrade_rollback.sh` | WSL | 6 of 6 |
| `bash tests/kinghost/implantacao.sh` | WSL | KingHost installation redone in a temporary folder |
| `python -B tests/panel/check_panel.py <pasta das telas>` | Windows | 53 of 53, at 1280 and 390 px, with no console errors |
| `python -B studio/test_studio.py` before the changes | WSL | 11 of 11 |

### Independent review and repeat from the ZIP

In WSL, inside the extracted `DomusMind` folder, use the Precision environments and point to the
local repository that contains base 1.0. The ZIP does not contain Git history. The
rollback test reads the base with `git archive` and uses a temporary folder. The test network
has only loopback and requires support for `unshare -Urn` and `ip`.

```bash
export DM_BASE_REPO=/mnt/d/Projetos/DomusMind
export DM_VENVS="$HOME/dm11"
bash tests/isolated_wsl.sh
unshare -Urn bash -ec 'ip link set lo up; ~/dm11/studio/bin/python -B tests/bench/skill_pending.py'
```

In PowerShell, with Docker Desktop running on the local `desktop-linux` context, run
`python -B tests/docker_studio.py`. It creates a temporary project, checks the
two Compose files, builds the image and tests the service with no external network,
no published ports and a temporary `/data`. It checks the dashboard, health,
writes and authentication on the bridge. It runs 59 tests that are also part of the 95.
It removes only the test project and the corresponding local image.

## T01–T16

| ID | Status | Evidence | Nature and limits |
|---|---|---|---|
| T01 Clean installation | **passed** | `upgrade_rollback.sh` and `docker_studio.py` | WSL and Docker Engine 29.6.2 on Docker Desktop, synthetic credentials |
| T02 Update from 1.0 | **passed** | `upgrade_rollback.sh`, `test_store.py` | real 1.0 and 1.1 servers, synthetic data |
| T03 Original suite | **passed** | `test_studio.py`, unchanged | simulated |
| T04 Real test HA | **passed** | `test_config_flow`, `test_load_ask_unload` | real HA core in pytest, real Studio over HTTP. Not the full `hass` process |
| T05 Simulated terminal | **passed** | `test_load_ask_unload`, `test_follow_up_as_echo_dot_assist`, `test_tts_return_channels` | real pipeline up to TTS_END with a simulated media generator and separate channels. No physical audio |
| T06 Two terminals | **passed** | `test_two_terminals_do_not_mix`, `test_origin_comes_from_assist` | synthetic cameras |
| T07 Missing or revoked origin | **passed** | `test_untrusted_origin_never_captures`, `test_credentials_are_separate`, `test_wrong_link_is_refused` | captures counted: zero |
| T08 Nonexistent or powered-off camera | **passed** | `test_missing_or_dead_camera`; `backend/tests/test_voice_routes.py` | simulated failure |
| T09 EMEET and phone | **EMEET passed; phone simulated** | `check_panel.py` and manual test with the camera | phone only through a 390 px width |
| T10 Local privacy | **passed on an isolated network** | `test_strict_local_has_no_external_call`, `test_ollama_failure_does_not_fall_back` | simulated transport in WSL with loopback only. Does not certify the home network |
| T11 Simulated Gemini | **passed** | `test_gemini_simulated` | no real calls |
| T12 Slow, repeated and expired skill | **passed** | `test_slow_repeated_and_expired`, `test_voice_timing`, `test_lambda.py` | simulated time |
| T13 Adversarial content in an image | **passed** | `test_text_in_image_runs_nothing` | simulated model response |
| T14 HA and Sonoff | **virtual entity passed; Sonoff not run** | `test_virtual_entity`, `test_panel_only_tests_virtual_entities` | simulated HA API |
| T15 Gamer92000 reference | **adapted case passed; hardware not run** | `test_follow_up_as_echo_dot_assist`, `test_failed_bridge_does_not_storm` | no ESPHome protocol and no audio. See [REUSO.md](REUSO.md) |
| T16 Final package | **passed in a test environment** | CRC, single root, inventory, credential inspection and a new run after extraction | startup scripts checked by syntax. Compose exercised with an isolated override |

## Not run

| Item | What is missing |
|---|---|
| Shared network with production HA | the optional file passed `config -q`. No connection to the home |
| Gemini with real camera and microphone | use by the user; with synthetic data, it worked on December 25, 2026 |
| Real Hikvision | current IP, channel and credential; the example address did not respond |
| Skill on an Echo | published site, Amazon account and authorization |
| Satellite, audio, Whisper and Piper | configured device and pipeline |
| Sonoff | supervised test of one light and one routine |
| YOLO | not evaluated |

## Measurements

The two scripts that use real Ollama replace settings. Run them only against
a disposable instance, with test credentials and `DM_DISPOSABLE_BENCH=1`.
The Ollama measurements below are from the initial delivery.

Windows, real Ollama, v2 bridge, drawn scene, 30 queries per scenario plus the first one. To reproduce:
`tests/bench/bench_bridge.py <modelo>`.

| Model | Scenario | p50 | p95 | Correct | VRAM |
|---|---|---|---|---|---|
| `qwen3.5:4b` | text | 266 ms | 391 ms | 28 of 31 | ~5.0 GB |
| `qwen3.5:4b` | vision | 578 ms | 797 ms | 28 of 31 | |
| `gemma4:e4b` | text | 235 ms | 282 ms | 31 of 31 | ~9.5 GB |
| `gemma4:e4b` | vision | 515 ms | 547 ms | 0 of 31 | |

- The vision criterion is strict. `gemma4:e4b` described "dois objetos retangulares" (two rectangular objects), without stating that they were boxes.
- First response, with the model out of memory: `qwen3.5:4b` 6.7 s for text and 22.1 s for vision; `gemma4:e4b` 10.6 s for text.
  In the skill, this produces a pending notice; say "resultado" (result) afterwards.
- A drawing does not measure accuracy with a real camera. The times include neither voice nor RTSP capture.
- Observed cost: none, since only the local model was used.

### Camera and Alexa chain with a real model

Windows, Studio in Docker, real Ollama, strict local mode. The scripts were temporary and no images were saved.

**EMEET PIXY through the dashboard.** The camera turned off right after the capture in both tests.

| Frame | Model | Describe, including load | Other questions |
|---|---|---|---|
| 640×480 | `qwen3.5:4b` | 7.9 s | ~1.1 s |
| 640×480 | `gemma4:e4b` | 7.9 s | ~0.4 s |
| 640×480 | `qwen3.5:9b` | 16.5 s | 0.8 to 2.3 s |
| 640×480 | `gemma4:12b` | 29.9 s | ~0.8 s |
| 1280×720 | `qwen3.5:4b` | 9.9 s | 1.2 to 1.7 s |

In the first frame, the four models described the same room and none claimed to see sky; one disagreed with the others about whether there was
a box. These are two frames, with no verified ground truth: they do not measure accuracy.

**Alexa chain.** Simulated Alexa and camera; real site, agent, Studio in Docker and `qwen3.5:4b`, with the model already loaded.
Eight requests answered without needing "resultado" (result): median of 1.1 s and maximum of 1.5 s. This does not include the internet, voice or Amazon.
All five steps on the Help screen were completed.

### 1.0 and 1.1, same machine, model and image

`POST /ask` with `gemma4:e4b`, through `tests/bench/compare_versions.py`. The fixed image favors the Ollama cache.

| Version | Text | Image |
|---|---|---|
| 1.0 | 0 of 5; p50 3656 ms until the error | 0 of 6; p50 3421 ms until the error |
| 1.1 | 30 of 30; p50 328 ms, p95 344 ms | 30 of 30; p50 297 ms, p95 391 ms |

The difference comes from disabling the model's reasoning, which used up the response limit in 1.0. It does **not** indicate that 1.1 is
faster with models that do not reason: that was not measured.

### Pilot goals

| Goal | Status |
|---|---|
| Zero camera or terminal mix-ups | met in the tests |
| Zero external traffic with blocking on | met in the HTTP test on an isolated network |
| Zero duplicate actions | met with a virtual entity |
| Initial bridge response within 4 s | `skill_pending.py` on local ASGI, 30/30 pending requests recovered in three batches of ten terminals. p50 of 3446 ms and p95 of 3467 ms for the initial response with the capture artificially delayed by 3.6 s. Excludes network, Lambda, synthesis and Alexa |

## Test environments

`tests/run_wsl.sh` uses `~/dm11`, or the folder in `DM_VENVS`. With [uv](https://docs.astral.sh/uv/) in WSL, in the project root:

```bash
E=~/dm11
uv venv -p 3.12 $E/studio && uv pip install -p $E/studio/bin/python -r studio/requirements.txt
uv venv -p 3.12 $E/backend && uv pip install -p $E/backend/bin/python -r backend/tests/requirements.txt
uv venv -p 3.9 $E/kh3.9 && uv pip install -p $E/kh3.9/bin/python virtualenv -r tests/kinghost/requirements.txt
uv venv -p 3.14 $E/ha && uv pip install -p $E/ha/bin/python -r tests/ha/requirements.txt
bash tests/run_wsl.sh
```

`pymicro-vad` and `pyspeex-noise` may require a C++ compiler. There was no `g++` here, so `ziglang` was used with an
adapter. The recipe above, in a new environment and with `g++`, was not run in full.

The dashboard check runs on Windows because the browser in WSL requires a library that depends on `sudo`:

```powershell
python -m venv $env:TEMP\dm-painel
& $env:TEMP\dm-painel\Scripts\python -m pip install -r studio/requirements.txt playwright
& $env:TEMP\dm-painel\Scripts\python -B tests/panel/check_panel.py $env:TEMP\dm-telas
```
