# Database and initial settings

Studio stores settings, enrollment data and memories in PostgreSQL in Docker. The `studio/.env` file stores system credentials. You can also specify cameras and a Gemini key there to simplify setup after a reset.

| Location | Contents |
|---|---|
| `settings` table | Cameras, keys, faces, voices, routines and preferences, with one row per category |
| `memories` table | Conversations and memories |
| `studio/.env` | System credentials, `STORAGE_KEY` and optional initial settings |

Studio encrypts cameras, keys, faces, voices and routines with `STORAGE_KEY`. Keep a backup of `.env`. You need the original key to read this data.

## Initial settings in `.env`

`setup_studio.py` generates a commented template. Remove the leading `#` and fill in your values.

```env
GEMINI_API_KEY='your-key'
GEMINI_IMAGES=yes
CAMERA_1='Entrance | Garage | hikvision | 192.168.0.10 | admin | camera-password'
CAMERA_2='Living room | Living room | yoosee | 192.168.0.11 | admin | NVR-connection-password'
```

- Enter the camera name, room, brand, IP address, username and password in that order. Use single quotes around the entire entry. The password cannot contain `'` or `|`.
- Supported brand values include `hikvision`, `yoosee`, `intelbras` (also for Dahua), `tapo` and `reolink`. For another brand, use `outra` and append a `|` followed by the RTSP path.
- Studio imports each entry once at startup. Editing the entry updates the camera. Deleting a camera in the dashboard keeps it deleted unless you change the entry.
- **Vision** shows the reason for an invalid entry without displaying the password.
- **Passwords appear in plain text.** Git ignores this file. Keep it private.

Hikvision and Yoosee cameras have been tested. Other brands use their typical stream paths.

## First use

If both the database and `.env` are empty, the dashboard shows one setup step at a time. Choose the AI first, then configure and test the camera. You can continue with just a webcam.

## Operations

| Task | Instructions |
|---|---|
| Inspect settings | `docker exec domus-studio-db-1 psql -U domus -d domus -c "select name, length(body), updated from settings"` |
| Back up everything | Run `docker exec domus-studio-db-1 pg_dump -U domus -Fc -f /tmp/domus.dump domus` and `docker cp domus-studio-db-1:/tmp/domus.dump .`. Also back up `studio/.env`. |
| Start over | Removing the project's Docker volumes erases stored data. Only the cameras and key configured in `.env` return automatically. |

Studio **will not start** if the database is unavailable. This prevents an empty dashboard from making saved data appear lost. Open Docker and start Studio again.

## Migration from files

On the first run with an empty database, Studio copies the files from the data directory into PostgreSQL, verifies the contents and moves the originals to `antes-do-banco/`. To roll back, stop Domus, move the files back and run version 1.4.0. Later changes remain only in PostgreSQL. Deleting all face or voice profiles also deletes the corresponding pre-migration backup.
