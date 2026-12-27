# Faces: enrollment and identification

Domus enrolls the faces of people who consent and recognizes them in images from the Studio dashboard. Everything runs on this computer.

Authority: tests > code > documentation.

| Document | Purpose |
|--------|--------|
| [nao-quebrar.md](nao-quebrar.md) | **Read before making changes** |
| [decisoes.md](decisoes.md) | Design rationale, measurements, and pending items |
| [../implementacao/contrato.md](../implementacao/contrato.md) | Routes, errors, and limits |

| Code | Role |
|-----|------|
| `studio/faces.py` | Engine (YuNet and SFace), encrypted enrollment, phrases and responses |
| `studio/server.py` | Routes `/faces…`; `panel_face`, `who_speaks`, and `name_allowed` in `/ask` |
| `studio/test_faces.py` | Tests with simulated engine, run via `tests/run_wsl.sh` |
| `tests/bench/bench_faces.py`, `faces_real.py` | Performance measurement with real models and the LFW dataset |

**Status on December 25, 2026:** server and screen ready. 🔴 The Docker build and the test with people at the webcam are still pending.

**Models:** Docker downloads the models when building the image. Outside Docker, run `python faces.py` in `studio/`: downloads 39 MB to `studio/.modelos` (or `DM_FACES`) and verifies the SHA-256 checksum.

**Data:** `faces.bin`, stored in the same volume as `settings.bin` and using the same `STORAGE_KEY`. Stores names, signatures, and dates; never photos. To revert, go back to the previous version: 1.1.0 ignores this file. Delete the faces first if you don't want to keep them.
