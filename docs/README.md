# DomusMind documentation

Start with the user guide in [English](guia/en.md), Portuguese or Spanish ([all languages](guia/README.md)). It covers installation, conversation and devices. You can also follow the [installation and upgrade instructions](../LEIA_PRIMEIRO.md).

## Using DomusMind

| Guide | Topics | Status |
|---|---|---|
| [Studio](studio/README.md) | Dashboard, voice bridge and Home Assistant integration | 1.1 implemented; physical validation incomplete |
| [AI models](ia/README.md) | Model selection and offline operation | Local mode tested on this machine; Docker not run |
| [Cameras](studio/cameras.md) | Live video, RTSP and Yoosee | Tested with Hikvision and Yoosee |
| [Routines](rotinas/README.md) | Camera monitoring, alerts and scheduled actions | Tested with simulations and the real Gemini; tests with people and cameras pending |
| [Memory](lembrar/README.md) | Household memory and conversation history with PostgreSQL and pgvector | Tested with simulations and the real Gemini |
| [Faces](rostos/README.md) | Enrollment and recognition | Ready; tests with people pending |
| [Voices](vozes/README.md) | Speaker recognition | Experimental; tests with people pending |
| [Lights and smart plugs](casa/README.md) | Device discovery and control without opening Home Assistant | Tested with a real Home Assistant, without a physical device |
| [Alexa](alexa/README.md) | Setup and voice commands | Tested with a simulated Alexa |
| [KingHost](kinghost/README.md) | Hosting the Alexa bridge | Tested with simulations; not published yet |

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
- [Voice 1.1 handoff, validation and rollback](voice-1.1/HANDOFF.md). Reviewed; physical tests pending.
- [Studio and Platform design review](avaliacao-studio-platform.md). The retired Platform is available under the `platform-2.0.5` tag.
