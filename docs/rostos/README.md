# Faces: enrollment and identification

With consent, Domus enrolls faces and identifies people in the Studio camera feed. All processing occurs on this computer.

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

**Models:** Docker downloads the models when building the image. Outside Docker, run `python faces.py` in `studio/`: downloads 39 MB to `studio/.modelos` (or `DM_FACES`) and verifies the SHA-256 checksum.

**Data:** `faces.bin`, stored in the same volume as `settings.bin` and using the same `STORAGE_KEY`. Stores names, signatures, and timestamps; never actual photos. To revert, restore a previous version: version 1.1.0 ignores this file. Delete face data before, if you don't want to retain them.
