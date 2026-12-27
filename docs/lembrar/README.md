# Remember: Memory and History in Studio

What people have told Domus, whom they introduced, what happened in the house, and all the conversations. Stored in PostgreSQL on this computer.

Authority: tests > code > documentation.

| Document | Purpose |
|--------|--------|
| [nao-quebrar.md](nao-quebrar.md) | **Read before making changes** |
| [decisoes.md](decisoes.md) | Design rationale, measurements, and limits |

| Code | Role |
|-----|------|
| `studio/recall.py` | Rules, speech interpretation, time periods, and the texts sent to the model |
| `studio/bank.py` | PostgreSQL with pgvector: a single table, `memories` |
| `studio/meaning.py` | Meaning of a sentence as 384 numbers (embedding), on the processor |
| `studio/server.py` | `memory_request`, `introduce`, `learn`, `past_note`, `audit`, `settle`, routes `/memory` |
| `studio/web/memory.js` | **Memory** screen |
| `studio/test_recall.py`, `test_bank.py` | Rules with a simulated database; real, disposable PostgreSQL |
| `tests/bench/recall_real.py`, `bench_meaning.py` | Conversations with the real Gemini; search quality |

## Speaking

| Say | Result |
|----|--------|
| "My sister Júlia lives in Natal" | Learns on its own, without saying so |
| "Remember that I like the light very dim at night" | Stores and confirms |
| "This is Lara, my daughter", with her on camera | Stores who she is and asks for permission to store her face |
| "Who is this?", in another conversation | "Looks like Lara. Lara is the user's daughter." |
| "I no longer like coffee with sugar" | Corrects old memory |
| "Forget that information about the key" | Removes it from memory |
| "Don't save this conversation" | Deletes it and stops saving this conversation, in the history too |
| "And that car problem?" | Finds the old conversation by meaning, even with different words |
| "What happened last week?", "three days ago", "in March" | Answers from the records and says when the camera was not watching |

## What is stored

| Data | `kind` | Does the model read it? | Default |
|------|--------|----------------------|--------|
| Memories | `fact` | The ones that help with the question | yes |
| Conversations, for recall | `talk` | Up to 5 similar ones; 12 if asked about them | yes |
| **Complete history, for auditing** | `log` | **Never** | yes |
| Visits on camera, alerts, and devices | `event`, `span` | If asked about the past | yes |

- Retention: forever. It can be 1 year, 90, or 30 days. Each item can be turned off separately on the **Memory** screen; turning it off deletes its data.
- Images and audio are never stored.
- With Gemini, the memories and excerpts that help are sent to Google along with the question; speech that seems to state something goes to the reader that does the learning. In local mode, nothing leaves the computer.

## Audit History

- Records every utterance and response from the dashboard, Alexa, and satellites, the errors, and what the routines said, with date, channel, recognized person, model, and time taken.
- In **Memory → Conversation history**: search by word or day, download as a spreadsheet (`/memory/log.csv`), or delete.
- **Forgetting a memory does not delete the history.** To do so, use **Delete history**.
- Speech containing a password or code becomes "[fala com senha ou código: não guardada]" (speech with password or code: not saved). A refused conversation leaves only a mark that it existed.
- The downloaded spreadsheet is not encrypted.

## Who owns each memory

- Anyone recognized by face or voice has their own memories, which only enter conversations with them. Without recognition, the memory applies to the whole household.
- **Anyone who opens the dashboard sees everything.** This separates conversations; it is not a vault between residents.

## Database

- Container `db` in `studio/compose.yaml`, volume `memory_data`, port 5433 on this computer only. Password is `DB_PASSWORD`, created by `setup_studio.py`.
- Text is encrypted with `STORAGE_KEY` before it goes in. **Readable in the database:** dates, type, conversation code, and the vectors, from which the topic can be inferred.
- Studio [does not start without the database](../studio/banco.md). If it goes down later, Domus chats and controls the house, but does not remember. Conversations wait in the process memory and are stored when the database comes back.
- **Backup:** `docker compose -f studio/compose.yaml exec db pg_dump -U domus domus > memoria.sql`, along with the `studio/.env`. Without `STORAGE_KEY`, the backup cannot be opened.

**Status on December 26, 2026:** 🟢 simulated tests, real PostgreSQL, screen in Chrome, and 20 of 20 conversations with the real Gemini. 🔴 Still to be used with real residents, faces, and cameras.
