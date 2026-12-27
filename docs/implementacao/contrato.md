# Contract between server and interface

Version 6 · December 26, 2026. Adds `/ha` to Studio, described in [casa/](../casa/README.md). The rest has not changed.

| Part | Status |
|---|---|
| Faces | Server and screen ready. Schema: [rosto.openapi.json](rosto.openapi.json) |
| Memory and history | Studio `/memory` routes. See [lembrar/](../lembrar/README.md) |

## Checkout findings

- Studio (`studio/`) has an administrator token, an encrypted vault, and a webcam. That is why faces live there.
- Studio has no accounts: anyone with the `ADMIN_TOKEN` can see and delete all faces.

## Studio files

`GET /assets/faces.js` serves `studio/web/faces.js`. Any other new file in `web/` must be added to the list in `server.py:asset`.

## Face routes

All on the dashboard (port 8787), with `Authorization: Bearer <ADMIN_TOKEN>`. They do not exist on the voice bridge (8011).

| Route | Body | Response |
|---|---|---|
| `GET /faces` | — | State |
| `POST /faces/settings` | `{"enabled": true, "cloud_name": false}` | State. Always send both fields |
| `POST /faces/check` | `{"image": "<JPEG base64>"}` | `{"ok": false, "code": "too_small", "message": "…"}`. Stores nothing |
| `POST /faces/people` | `{"name": "Ana", "images": [3 a 5], "consent": true}` | State. With `person_id`, replaces the photos |
| `POST /faces/people/{id}` | `{"name": "Aninha"}` | State |
| `DELETE /faces/people/{id}` | — | State. Works with the feature turned off |
| `DELETE /faces` | — | State. Deletes everyone and turns it off |
| `POST /faces/identify` | `{"image": "…"}` | `{"faces": [{"person": {"id": "p-…", "name": "Ana"}, "box": [83, 83, 833, 833]}]}` |

State:

```json
{"available": true, "broken": false, "enabled": true, "cloud_name": false,
 "min_samples": 3, "max_samples": 5, "max_people": 20,
 "people": [{"id": "p-0123456789ab", "name": "Ana", "samples": 3, "consent_at": 1798221600.0,
             "updated_at": 1798221600.0, "outdated": false}]}
```

- `box` is `[x, y, largura, altura]` (x, y, width, height) in thousandths of the image **sent**. If the video is mirrored on screen, mirror the box.
- `person: null` is a face that was seen but not recognized. An empty list means no face.
- Image: JPEG, base64 without `data:`. The entire body, with all photos, is limited to 2.3 MB (413). Use up to 640 px in width.

## Errors

`{"detail": "texto em português", "code": "…"}`. Decide by `code`; show `detail` translated through `i18n.js`.

| HTTP | `code` |
|---|---|
| 404 | `not_found` |
| 409 | `disabled`, `store_broken`, `name_taken`, `already_enrolled`, `full` |
| 422 | `no_face`, `many_faces`, `too_small`, `bad_light`, `blurry`, `samples_differ`, `bad_name` |
| 503 | `models_missing` |

Without `code`: 400 `JPEG inválido.` (invalid JPEG), 403 wrong token, 413 body too large, and 422 for validation (missing consent, fewer than 3 photos).

## Change to `POST /ask`

The request does not change. The response may gain two optional fields:

- `person: {"id", "name"}`: the only person in the image, recognized.
- `action: "open_faces"`: the person asked to enroll or delete their face. Open the faces screen. Nothing was saved or deleted.

"Who am I?" and "who is there?" have a fixed answer (`provider: "local"`, `model: "rostos"`), if the feature is on.
Without `image`, the answer asks the person to turn on the webcam.

Camera fields:

- `view` in the request: id of the network camera that `image` came from.
- `patient: true` in the request: if the search takes long, the response comes right away, with `later: "<chave>"` and the notice in `answer`. The rest comes from `GET /ask/{chave}`, only once.
- `shots` in the response: the images consulted, with the camera name. Do not store them.

## Voice routes

Only on the dashboard, like the face routes. The state, errors, and codes are the same; details in [vozes/](../vozes/README.md).

| Route | Body |
|---|---|
| `GET`, `DELETE /speakers` | — |
| `POST /speakers/settings` | `{"enabled", "cloud_name"}` |
| `GET`, `POST /speakers/guard` | `{"enabled"}`: obey only enrolled voices |
| `POST /speakers/check`, `/speakers/identify` | `{"audio": "<WAV base64>"}` |
| `POST /speakers/people` | `{"name", "audios": [3 a 5], "consent": true, "person_id"}` |
| `POST`, `DELETE /speakers/people/{id}` | `{"name"}` to rename |

- Audio: 16 kHz WAV, mono, 16-bit, up to about 15 s. With five recordings, use up to 9 s in each.
- `identify` returns `{"heard", "person"}`. `heard`: `ok`, `unknown`, or `short` (too little speech to decide).
- Specific codes, 422: `too_short`, `too_quiet`, `too_loud`, `bad_audio`.
- `POST /listen` may also return `heard`, `person`, and `trust`. Pass them on in `POST /ask` as `heard`, `speaker` (the `id`), and `trust`; without `trust`, with the lock on, the speech is treated as a stranger's.
- `/ask` may return `action: "open_voices"` and `private: true`. With `private`, do not send the answer to the Gemini voice.

## Rules the interface must not break

- `consent: true` only with a box ticked by the person, never pre-ticked.
- A recognized face does not unlock any screen, action, or data. Write "looks like", not "is".
- Do not store photos or names in `localStorage`; discard the photos when finishing, canceling, changing screens, or leaving.
- `cloud_name` must say that the recognized name goes to Google.
