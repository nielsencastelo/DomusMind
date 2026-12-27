# Decisions

## 25/12/2026 · Bridge Also in Docker

Origin: user request, who uses KingHost (without containers) and a VPS.

| Decision | Reason |
|--------|--------|
| Same Django code in all three locations; only the entry point changes (`domus.wsgi` or `wsgi_docker.py`) | One place to fix |
| Caddy on the VPS | Automatically obtains and renews the certificate |
| A process with 16 threads | Each utterance occupies a thread for up to 5.5 seconds |
| `simular` command, only available via the server terminal | Tests the path without Alexa and without triggering an exception in the signature |
| Agent accepts `http://host.docker.internal` | It's the host machine; any other address requires HTTPS |

**Verified:** `test_simulated_question`; Docker container behind Caddy with local HTTPS; bridge, agent, Studio, and Gemini real chains, in Docker, with responses taking about 1.8 seconds. **Pending** 🔴: `vps.sh` was only checked for syntax; it lacks execution on the VPS with real domain and certificate.

## 24/12/2026 · Own Website Instead of Lambda and Tunnel

Origin: user request, who already hosts Django systems on KingHost. The folder structure came from those systems.

| Decision | Reason |
|--------|--------|
| The home computer retrieves the questions | Eliminates tunnel, open port, and Cloudflare domain requirement |
| Short, repeated query, fast only during conversation | A long connection would block a shared hosting process |
| Own SQLite database | Does not use databases from other systems; volume is minimal |
| Signature verified with `asn1crypto` | `cryptography` is compiled and may fail on several systems running Apache |
| Uses Studio's v1 bridge | Same permissions, recovery via "result", and protection against repetition |
| Authorization by command, not in `.env` | Does not require restarting Apache |

**Verified:** 13 tests in Python 3.9 with Django 4.2 and in Python 3.12 with Django 5.2; real Amazon public chain from 2023 accepted at the correct date; reinstalled with `virtualenv` and `domus.wsgi`. Local round-trip: median of about 0.4 seconds, without internet or real model.

**Pending** 🔴
- Publication on KingHost: Python version, panel-created address, and write permission must be confirmed there.
- Test with real Amazon and Echo devices.

Lambda remains available as an alternative, in [ALEXA.md](../voice-1.1/ALEXA.md).
