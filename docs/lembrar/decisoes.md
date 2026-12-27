# Decisions

## 26/12/2026 · Database, search by meaning, people, and auditing

Origin: user request for PostgreSQL with pgvector, remembering the way a person does, recognizing Lara in another conversation, and the full history in the database for auditing.
Replaces, from the entry below: no vector database, conversations disabled by default, and nothing stored without a request.

| Decision | Reason |
|--------|--------|
| PostgreSQL with pgvector in a container, without Redis or accounts | User's choice; a single service |
| One table, encrypted text, words and owners as HMAC codes | Search by word and by person without the database reading the content |
| Unencrypted vectors | pgvector needs them to search |
| No vector index: compares all of them | 20,000 conversations in about 60 ms, without losing results |
| Multilingual MiniLM, 135 MB with the vocabulary, and not E5-small | Facts: 17 versus 15 of 20 in first place, and it separates unrelated topics better |
| Threshold of 0.30 to remember without being asked | The right conversations fall between 0.27 and 0.79; an extra excerpt costs little and the model ignores it |
| Facts and events also in RAM; conversations only in the database | Fast response with no limit on conversations |
| Learning reads only the person's speech, after the response | Does not delay the conversation, and text from a page or image does not become memory |
| The speaker's name is written here ("do usuário", the user's, becomes "de …", of …) | The reader does not need to know who spoke |
| Face only after a "yes", with the signature waiting in RAM | Another person's biometric data |
| History (`log`) separate from what is remembered (`talk`) | The audit stays complete and what was forgotten does not return to the conversation |

**Measurement:** searching for a conversation using different words, 11 of 11 in first place (`bench_meaning.py`, small sample); `recall_real.py`, 20 of 20.
**Fixed:** saving a fact stored the pending conversations without a vector (`test_bank.py`); with Lara on camera, the response talked to her and not about her.
🟡 A face introduced in conversation has one or two samples; enrollment on the Faces screen uses five and recognizes better.
🟡 Slang and nicknames may not be found: "meu bichinho" (my little pet) did not find "Thor".
🟡 When the speaker is not recognized, "minha filha" (my daughter) becomes "filha do usuário" (the user's daughter), whoever that is.

## 26/12/2026 · Memory and history in Studio

Origin: the user only uses Studio and asked to bring over only the best of the Platform.

| Decision | Reason |
|--------|--------|
| Bring the rules from `facts.py` and the idea of the history, not the services | The Platform requires PostgreSQL, Redis, an account, and login for the same result |
| No vector database or RAG | There are up to 300 short facts: they fit in the question or can be found by words. Revisit if it becomes a document library |
| The model interprets the request in a fixed format; the server decides and saves | Understands "não gosto mais de…" (I no longer like…) without dozens of rules |
| Makes an extra model call only when the speech resembles a memory request | Ordinary questions keep the same speed |
| History goes to the model only when the question refers to the past | Cost and privacy |
| A single isolated image does not create a visit; up to 45 s without being seen is the same visit | Detector mistakes and people leaving the frame |
| Conversations disabled by default | There are other residents |

**Measurement:** `recall_real.py` 12 of 12 conversations; saving and correction in about 1 second.
🟡 The password filter works by words: a code without the word "senha" (password) gets through.
🟡 Deletion does not reach backup copies of the volume.
