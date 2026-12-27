# Limitations

- Docker validated with an isolated network and temporary data. The household installation is still pending.
- 🔴 The original release validation covered a real USB webcam, but no Echo, satellite, real RTSP camera, Sonoff, or audio. See the [current camera list](../../README.md#quick-start) for subsequent testing.
- The default model is `gemma3:4b`. If not installed, the Home screen prompts you to choose another model.
- Small models make mistakes with the camera. In the real test, two frames received different answers about whether there was a box.
- Until the first Alexa registration, v1 accepts local text from devices allowed in the Lambda. Vision requires registration.
- Updated installations do not automatically receive `ASSIST_TOKEN`. Without it, the `VOICE_TOKEN` serves all terminals.
- Text-based Assist does not supply a device ID. It can only ask general questions when that option is enabled.
- Tasks, memory, and the terminals' last contact are kept in RAM: a restart erases everything.
- Routes are chosen by phrases in Portuguese. An unusual construction may be treated as a general question.
- `settings.v1.bak` stores the most recent migration. Older backups receive a suffix. See [ROLLBACK.md](../voice-1.1/ROLLBACK.md).
- YOLO has not been evaluated.
