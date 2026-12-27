# Comparison Base (F0)

Measured on 24/12/2026, before code changes. Base Git: `68876a4`.

## Environment

| Item | Value |
|------|-------|
| System | Windows 11 Pro for Workstations, WSL2 with Ubuntu 24.04 |
| GPU | RTX A2000 12 GB |
| Python | 3.12.3 in WSL for the Studio |
| Docker Compose | v5.3.1. Docker Desktop is disabled and kept that way to avoid restarting existing containers |
| Ollama | active on Windows, port 11434. `gemma3:4b`, default for Studio 1.0, not installed |
| Home Assistant | no active instance on port 8123 |
| Ports 8787, 8011, 8000, 8123, and 3000 | free |

## Original Suite

`studio/test_studio.py`, in isolated WSL environment: **11 of 11, in 4.010 s**. The file was not modified in version 1.1.

## Behavior of Version 1.0

| Theme | Previous Behavior | How Determined |
|------|-------------------|---------------|
| Terminal Context | Memory separated by device, provider, and model; no concept of conversation | code reading |
| Voice Response | Only the last task per device; repeated requests were not recognized | code reading |
| Camera | A single RTSP stream used for any room mentioned | code reading |
| Unknown Camera in Backend | An unknown camera name defaulted to the standard camera | code reading |
| Original Studio Chat | Only had a route capable of triggering devices | code reading |
| `/ask` with `gemma4:e4b` | 0 of 5 in text and 0 of 6 in image, all responses "Empty response"; p50 of 3656 and 3421 ms | measured with real Ollama |

The last line has a known cause: reasoning models consumed their output limit before responding.
Version 1.1 sends `think: false`. The full comparison is in [VALIDACAO.md](VALIDACAO.md#medições).
