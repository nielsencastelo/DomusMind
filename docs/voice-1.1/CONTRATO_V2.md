# Voice bridge contract

Port 8011. Only text goes in and only text comes out. Authentication: `Authorization: Bearer <token>`.

| Token | Serves |
|---|---|
| `VOICE_TOKEN` | `POST /voice` (v1). In v2, only Alexa terminals; if there is no `ASSIST_TOKEN`, all of them |
| `ASSIST_TOKEN` (optional) | In v2, Assist and simulated terminals |

## v1, preserved

`POST /voice` with `action` (`ask`, `camera` or `result`), `device` (64 hexadecimal digits) and `question` (up to 400
characters). Returns `speech`. Waits up to 3.4 s; after that it answers pending, and `result` retrieves the answer for 50 s.

Before the first Alexa registration, an unregistered device can ask local questions.
Camera and Gemini require registration. Deleting the last Echo keeps the list mandatory.
Lambda also sends an optional `request_id`, the SHA-256 of the Amazon request code.
Repeats of that ID do not trigger a new capture for five minutes. Without an ID, v1 only prevents
duplication while processing.

## v2

`GET /v2/ping`: authenticated test, with no camera, model or cost. Lists the active Assist terminals.

`POST /v2/voice`:

| Field | Rule |
|---|---|
| `request_id` | required, up to 80 characters; identifies the request |
| `conversation_id` | required; separates memory and result |
| `origin` | HA `device_id` (32 hexadecimal digits) or Echo hash (64) |
| `terminal_id` | optional; if present, it must match `origin` |
| `action` | `auto` (default), `ask`, `camera`, `result` or `cancel` |
| `camera_id` | optional; only among the terminal's cameras |
| `question` | up to 1000 characters |
| `locale` | accepted, no effect: the answer language is set in the dashboard |
| `wait` | wait in seconds, from 0 to 25; default 3.4 |

Example with a simulated terminal, the only kind that does not need `origin`:

```json
{"request_id":"test-0001","conversation_id":"sessao-teste-01","terminal_id":"bancada",
 "action":"camera","camera_id":"mesa-teste","question":"Há alguma caixa sobre a mesa?"}
```

```json
{"request_id":"test-0001","state":"completed","speech":"Vejo uma caixa sobre a mesa.",
 "source":"mesa-teste","simulated":true}
```

The real response also includes, when applicable, `route`, `model`, `capture_ms`, `inference_ms`, `captured_at`,
`frame_age`, `reused` and `needs_input` (the assistant asked a question and is waiting for an answer).

| State | HTTP | Meaning |
|---|---|---|
| `pending` | 202 | in progress; repeat the same `request_id` |
| `completed` | 200 | done |
| `failed` | error code | refusal (403), input (422), time limit (504), dependency (502 and others) |
| `expired` | 410 | more than 50 s have passed; make a new request |
| `cancelled` | 200 | cancelled by the user or by revocation |

| Other situation | HTTP |
|---|---|
| Invalid token or bridge disabled | 403, without `state` |
| Same `request_id` with different content | 409 |
| Terminal already busy, or 12 tasks in progress | 429 |
| Body over 16 KiB or without a length | 413 |

## Repeats

- Repeating the same `request_id` with the same content queries the task. There is no new capture and no new action.
- `wait` and `locale` may change between repeats.
- The `request_id` is remembered for up to 5 minutes, in RAM. Restarting the Studio erases the IDs. At 128 records, new requests receive 429 until a slot expires.
- The optional `cancel_id` restricts cancellation to the original task. The HA component sends this field.
- `result` returns the last task of the same conversation and reports `result_of` and `age`.
- Execution is limited to 35 s; at most one task per terminal.
- State is in RAM and in a single process: do not use multiple workers.
