# DomusMind documentation

Start with the [user guide](guia/en.md) or follow the [installation and upgrade instructions](../LEIA_PRIMEIRO.md).

## Using DomusMind

| Guide | Topics |
|---|---|
| [Studio](studio/README.md) | Dashboard, voice bridge and Home Assistant integration |
| [AI models](ia/README.md) | Model selection and offline operation |
| [Cameras](studio/cameras.md) | Live video, RTSP and Yoosee |
| [Routines](rotinas/README.md) | Camera monitoring, alerts and scheduled actions |
| [Memory](lembrar/README.md) | Household memory and conversation history with PostgreSQL and pgvector |
| [Faces](rostos/README.md) | Enrollment and recognition |
| [Voices](vozes/README.md) | Speaker recognition (experimental) |
| [Lights and smart plugs](casa/README.md) | Device discovery and control |
| [Alexa](alexa/README.md) | Setup and voice commands |
| [KingHost](kinghost/README.md) | Hosting the Alexa bridge |

## Development

| Component | Implementation |
|---|---|
| Studio and Home Assistant | `studio/`, `custom_components/domusmind/`, `tests/` |
| Local AI | `studio/local_voice.py`, `chat.py` |
| Routines | `studio/routines.py`, `people.py`, Routines screen |
| Memory | `studio/recall.py`, `bank.py`, `meaning.py`, Memory screen |
| Face and speaker recognition | `studio/faces.py` and `/faces`, `studio/speakers.py` and `/speakers` |
| Home Assistant | `studio/house.py`, `radar.py`, `/ha` |
| Alexa | Dashboard Help screen, `kinghost/`, `studio/relay_agent.py` |

- [Server and UI contract, version 4](implementacao/contrato.md)
- [Voice 1.1 handoff, validation and rollback](voice-1.1/HANDOFF.md)
- [Studio and Platform design review](avaliacao-studio-platform.md). The retired Platform is available under the `platform-2.0.5` tag.
