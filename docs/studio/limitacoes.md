# Limitations

- Docker validated with isolated network and temporary data. The home installation remains pending.
- The original release validation covered a USB webcam. See the [current camera list](../../README.md#quick-start) for subsequent testing.
- The default model is `gemma3:4b`. If not installed, the Home screen prompts you to choose another model.
- Small models fail on camera detection. In real testing, two frames received different responses regarding the presence of a box.
- Until the first Alexa enrollment, v1 accepts local text from devices released on Lambda. Vision requires enrollment.
- Updated installations do not automatically receive `ASSIST_TOKEN`. Without it, the `VOICE_TOKEN` serves all terminals.
- Text-based Assist does not supply a device ID. It can only ask general questions when that option is enabled.
- Terminal tasks, memory, and last contact remain in RAM: everything is lost on a restart.
- Routes are selected based on Portuguese phrases. An uncommon construction may be interpreted as a general question.
- `settings.v1.bak` stores the most recent migration. Older backups receive a suffix. See [ROLLBACK.md](../voice-1.1/ROLLBACK.md).
- YOLO has not been evaluated.
