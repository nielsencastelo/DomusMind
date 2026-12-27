# AI models in DomusMind

**One listens. One sees. One recognizes you. One responds. And you choose where they think: in the cloud or only on your computer.**

| Who | What they do for you | Where they run | Local mode |
|---|---|---|:---:|
| 🧠 **Qwen 3.5** or **Gemma**, via Ollama | Chats, interprets requests such as "brighten up this room" and describes the camera feed | your computer | ✅ |
| ✨ **Gemini Flash** | More accurate conversation and vision, with Google search | Google | — |
| 👂 **Whisper small** | Converts your speech into text | your computer | ✅ |
| 🗣️ **Kokoro** | Speaks in Portuguese, English, and Spanish, with a female voice | your computer | ✅ |
| ✍️ **Gemini Transcribe 1** | Converts your speech into text, knowing the names used in your home | Google | — |
| 🎙️ **Gemini TTS, voice Kore** | The most natural voice | Google | — |
| 🙂 **YuNet + SFace** | Greets by name anyone who authorized their face | your computer | ✅ |
| 🚶 **YOLOX-S** | Sees whether there are people on camera, for the [routines](../rotinas/README.md) | your computer | ✅ |
| 🔊 **CAM++** | Recognizes who is speaking | your computer | ✅ |
| 🧭 **MiniLM multilingual** | Finds in the [memory](../lembrar/README.md) what has the same meaning, even with different words | your computer | ✅ |

## Everything on This Computer

Choose **Assistant → Where Domus thinks → Everything on this computer, no internet**.

1. Install [Ollama](https://ollama.com) and download a vision model: `ollama pull qwen3.5:4b`. If the configured model is missing, Domus selects another already installed.
2. Install voice and listening capabilities, once and with internet, approximately 850 MB:

| How you run | Command |
|---|---|
| WSL | `powershell -ExecutionPolicy Bypass -File .\RODAR-WSL.ps1 -Local` |
| Docker on Windows | `.\INICIAR.bat -Local` 🟡 not run yet |
| Linux | `bash iniciar.sh --local` 🟡 not run yet |
| macOS (experimental) | `bash iniciar.sh --local` in Terminal. See [Mac setup](../guia/en.md#macos-experimental). |

- Your choices and the Gemini key come back when you leave local mode.
- Without this installation, local mode works with text, camera, faces, and devices.
- Internet search is disabled. Sonoff and other brands may need the internet on their own.
- Local mode blocks outbound requests from **Studio**. It does not cut off network access for other programs such as Ollama, Home Assistant, or the browser.

## What Changes in Practice

Measured on 26/12/2026: 12 cores and an RTX A2000 12 GB **busy with another training job**, so local model times are worse than normal. The benchmark used synthetic speech.

| | Gemini | Everything Local |
|---|---|---|
| Correct device commands | 19 out of 19 | 19 out of 19, using `qwen3.5:4b` |
| Text response | ~1 to 2 seconds | 1.4 to 4.5 seconds, with model already loaded |
| Listening to a phrase | not measured separately | ~2.6 seconds, on the processor |
| Starting to speak | not measured separately | 0.4 to 1.2 seconds |
| Describing the scene | got the side and the object right in the test | in two rounds, got the side wrong in one and the object wrong in both |
| Without internet | does not work | works |

To repeat: `tests/bench/chat_real.py`. Gemini's greatest gain is in **seeing**; there was no difference in **controlling the house** in this test.

## Licenses

| Model | License | Note |
|---|---|---|
| Whisper, faster-whisper | MIT | |
| Kokoro-82M | Apache-2.0 | The program that runs it, sherpa-onnx 1.13.8, includes espeak-ng, **GPL-3.0**. Check before distributing an image with local voice |
| YuNet, SFace, CAM++ | MIT, Apache-2.0, Apache-2.0 | [Faces](../rostos/decisoes.md), [Voices](../vozes/decisoes.md) |
| MiniLM-L12 multilingual | Apache-2.0 | ONNX conversion from `Xenova` |
| YOLOX-S | Apache-2.0 | [Routines](../rotinas/decisoes.md) |
| Qwen, Gemma, and others from Ollama | each has its own | Check on the model's page |

The downloaded files have their SHA-256 pinned in `studio/local_voice.py`, `faces.py`, `speakers.py`, `people.py`, and `meaning.py`.
