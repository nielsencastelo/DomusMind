# Comparison Baseline (F0)

Measured on 24/12/2026, before changing the code. Git base: `68876a4`.

## Environment

| Item | Value |
|------|-------|
| System | Windows 11 Pro for Workstations, WSL2 with Ubuntu 24.04 |
| GPU | RTX A2000 12 GB |
| Python | 3.12.3 in WSL for the Studio |
| Docker Compose | v5.3.1. Docker Desktop was off and was kept that way, to avoid restarting existing containers |
| Ollama | active on Windows, port 11434. `gemma3:4b`, the Studio 1.0 default, is not installed |
| Home Assistant | no active instance on port 8123 |
| Ports 8787, 8011, 8000, 8123, and 3000 | free |

## Original Suite

`studio/test_studio.py`, in isolated WSL environment: **11 of 11, in 4.010 s**. The file was not modified in version 1.1.

## Behavior of Version 1.0

| Topic | What existed | How it was determined |
|------|-------------------|---------------|
| Context between terminals | Memory separated by device, provider, and model; no concept of conversation | code reading |
| Result by voice | Only the last task of each device; resending the same request was not recognized | code reading |
| Camera | A single RTSP camera, used for any room mentioned | code reading |
| Nonexistent camera in the backend | An unknown name fell back to the default camera | code reading |
| Original chat through Studio | The only route was the one able to trigger devices | code reading |
| `/ask` with `gemma4:e4b` | 0 of 5 for text and 0 of 6 for images, all "Resposta vazia" (empty response); p50 of 3656 and 3421 ms | measured with real Ollama |

The last row has a known cause: reasoning models spent the output limit before answering.
Version 1.1 sends `think: false`. The full comparison is in [VALIDACAO.md](VALIDACAO.md#measurements).
