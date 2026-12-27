# Go Back to 1.0

Version 1.0 rejects the configuration file from 1.1. On the first startup, version 1.1 saves the original encrypted file as `settings.v1.bak` in the same volume. Rolling back restores this file.

**Preserve `studio/.env`.** Without the same `STORAGE_KEY`, no data can be read. Never use `docker compose down -v`.

Verified in WSL with both real servers and synthetic data: `bash tests/upgrade_rollback.sh`.
The Docker commands below **were not executed**, because Docker Desktop was turned off.

## Before Updating

Copy `studio/.env` to a location outside the project. In the `studio` folder, also copy the volume:

```bash
docker compose stop studio
docker run --rm -v domus-studio_studio_data:/data:ro -v "$PWD/../../domus-backup:/b" python:3.11-slim \
  tar -czf /b/studio_data.tgz -C /data .
```

In PowerShell, use `${PWD}` instead of `$PWD`, and write the second command on a single line without the slash.

Save the `.env` and the volume file separately: together, they reveal credentials.

## Roll Back

1. In the **1.1** `studio` folder, stop the service and replace the files. The 1.1 version is preserved:

   ```bash
   docker compose stop studio
   docker compose run --rm --no-deps studio python -c "import shutil,os; os.chdir('/data'); os.stat('settings.v1.bak'); shutil.copy2('settings.bin','settings.v2.bin'); shutil.copy2('settings.v1.bak','settings.bin'); print('ok')"
   ```

2. In the **1.0** `studio` folder, using the same `.env`, run `docker compose up -d --build`. The Docker project has the same name, so the volume remains the same.
3. Check `http://localhost:8787/health` and log in with the same `ADMIN_TOKEN`.

| Returns | Does Not Return |
|--------|-----------------|
| Camera, keys, and permissions as they were **on the day of the update** | Changes made after and terminal registrations, cameras, and entities. Remain in `settings.v2.bin` |

## Update Again After Rolling Back

Each new migration saves the most recent encrypted original in `settings.v1.bak`. If the previous content differs, Studio first preserves it in `settings.v1.<sha256>.bak`. Save external copies before each update and each rollback, including the `settings.v2.bin` file if it already exists.

## Other Components

| Component | How to Undo |
|---------|-------------|
| Home Assistant | "Remove" section of [INSTALACAO_HA.md](INSTALACAO_HA.md#remover) |
| Alexa | Put back `lambda_function.py` and `pt-BR.json` from 1.0; both 1.0 and 1.1 use version 1 |
| Sonoff and routines | Nothing to do; not modified |
| Backend | Return to previous files; no database migration occurred |

To pause without rolling back, uncheck "Enable voice bridge" in the dashboard or revoke the terminal.
