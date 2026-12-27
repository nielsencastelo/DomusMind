# Decisions

## 25/12/2026 · Bridge Also in Docker

Origin: request from the user, who has KingHost (no containers) and a VPS.

| Decision | Reason |
|--------|--------|
| Same Django code in all three places; only the entry point changes (`domus.wsgi` or `wsgi_docker.py`) | A single place to fix |
| Caddy on the VPS | Automatically obtains and renews the certificate |
| One process with 16 threads | Each utterance occupies a thread for up to 5.5 seconds |
| `simular` command, only from the server terminal | Tests the path without Alexa and without making an exception in the signature check |
| Agent accepts `http://host.docker.internal` | It's the machine itself; any other address still requires HTTPS |

**Verified:** `test_simulated_question`; container behind Caddy with local HTTPS; the real chain of bridge, agent, Studio, and Gemini, in Docker, with responses in about 1.8 seconds. **Pending** 🔴: `vps.sh` was only checked for syntax; it still has to be run on the VPS, with a real domain and certificate.

## 24/12/2026 · Own Website Instead of Lambda and Tunnel

Origin: request from the user, who already hosts Django systems on KingHost. The folder structure came from those systems.

| Decision | Reason |
|--------|--------|
| The home computer fetches the questions | No need for a tunnel, an open port, or a domain on Cloudflare |
| Short, repeated polling, fast only during the conversation | A long connection would tie up a process on the shared hosting |
| Its own SQLite database | Does not use the other systems' databases; the volume is minimal |
| Signature verified with `asn1crypto` | `cryptography` is compiled and may fail with several systems on the same Apache |
| Uses Studio's v1 bridge | Same permissions, recovery via "resultado" (result), and protection against repetition |
| Authorization by command, not in `.env` | Does not require restarting Apache |

**Verified:** 13 tests on Python 3.9 with Django 4.2 and on 3.12 with Django 5.2; real Amazon public certificate chain from 2023 accepted at the correct date; installation redone with `virtualenv` and `domus.wsgi`. Local round trip: median of about 0.4 seconds, without internet or a real model.

**Pending** 🔴
- Publishing on KingHost: the Python version, the address created by the dashboard, and write permission can only be confirmed there.
- Test with the real Amazon service and a real Echo.

Lambda remains available as an alternative, in [ALEXA.md](../voice-1.1/ALEXA.md).
