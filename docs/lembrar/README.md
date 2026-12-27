# Remember: Memory and History in Studio

What people told, who they introduced, what happened in the house, and all the conversations. Stored in the PostgreSQL database on this computer.

Authority: tests > code > documentation.

| Document | Purpose |
|--------|--------|
| [nao-quebrar.md](nao-quebrar.md) | **Read before making changes** |
| [decisoes.md](decisoes.md) | Design rationale, measurements, and limits |

| Code | Role |
|-----|------|
| `studio/recall.py` | Rules, speech reading, periods and texts sent to the model |
| `studio/bank.py` | PostgreSQL with pgvector: a table, `memories` |
| `studio/meaning.py` | Meaning of a phrase in 384 numbers (embedding), processed in the model |
| `studio/server.py` | `memory_request`, `introduce`, `learn`, `past_note`, `audit`, `settle`, routes `/memory` |
| `studio/web/memory.js` | Memory screen |
| `studio/test_recall.py`, `test_bank.py` | Rules with simulated database; real PostgreSQL and disposable database |
| `tests/bench/recall_real.py`, `bench_meaning.py` | Conversations with real Gemini; quality of search results |

## Speaking

| Say | Result |
|----|--------|
| "My sister Julia lives in Natal" | Learns independently, without notification |
| "Remember that I like the dim light at night" | Stores and confirms |
| "This is Lara, my daughter", with her in the camera | Records who she is and requests permission to store her face |
| "Who is this?", in another conversation | "Looks like Lara. Lara is the user's daughter." |
| "I no longer like coffee with sugar" | Corrects old memory |
| "Forget that key information" | Removes from memory |
| "Don't save this conversation" | Deletes and stops saving this conversation, including from history |
| "And that car problem?" | Finds the old conversation by meaning, even with different words |
| "What happened last week?", "three days ago", "in March" | Answers based on records and notes when the camera was not active |

## What is stored

| Data | `kind` | Does the model read? | Default |
|------|--------|----------------------|--------|
| Memories | `fact` | Those that help answer questions | yes |
| Conversations, for recall | `talk` | Up to 5 similar ones; 12 if asked about them | yes |
| **Complete history, for auditing** | `log` | **Never** | yes |
| Camera visits, alerts, and devices | `event`, `span` | If asked about the past | yes |

- Duration: forever. Can be 1 year, 90, or 30 days. Each item can be disabled individually on the **Memory** screen; disabling deletes it.
- No images or audio are stored.
- With Gemini, memories and helpful excerpts are sent to Google along with the question; speech that seems to convey information is sent to the reader that learns. In local mode, nothing is sent outside.

## Audit History

- Records every utterance and response from the dashboard, Alexa, and satellites, errors, and what routines said, with date, channel, recognized person, model, and time.
- In **Memory → Conversation History**: search by word or date, download as spreadsheet (`/memory/log.csv`), or delete.
- **Forgetting a memory does not delete the history.** To do so, use **Delete History**.
- Speech with password or code becomes "[speech with password or code: not saved]". Rejected conversations leave only a mark of existence.
- Downloaded spreadsheets are not encrypted.

## Who owns each memory

- Anyone recognized by face or voice has their own memories, which only enter conversations with them. Without recognition, memories apply to the entire house.
- **Anyone who opens the dashboard sees everything.** This is a conversation separation, not a shared vault between residents.

## Database

- Container `db` in `studio/compose.yaml`, volume `memory_data`, port 5433 on this computer only. Password is `DB_PASSWORD`, created by `setup_studio.py`.
- Text enters encrypted with `STORAGE_KEY`. **Readable in the database:** dates, type, conversation ID, and vectors—enough to infer the topic.
- Without the database, Domus can talk and control the house, but cannot remember. Conversations wait in the process memory and enter when the database becomes available again.
- **Backup:** `docker compose -f studio/compose.yaml exec db pg_dump -U domus domus > memoria.sql`, along with the `studio/.env`. Without `STORAGE_KEY`, the backup cannot be opened.
