# Decisions

## 26/12/2026 · Bank, search for meaning, people, and audit

Origin: user request for PostgreSQL with pgvector, memory as a person's recollection, recognizing Lara in another conversation, and full history in the database for audit.
Replaces the following: no vector database, conversations disabled by default, and nothing stored without explicit request.

| Decision | Reason |
|--------|--------|
| PostgreSQL with pgvector in container, without Redis or account | User's choice; a single service |
| One table, encrypted text, words and owners in HMAC code | Enables search by word and by person without the database reading content |
| Vectors without encryption | Required by pgvector for search |
| No vector index: compares all | 20,000 conversations in about 60 ms, without losing results |
| MiniLM multilingual, 135 MB with vocabulary, not E5-small | Facts: 17 vs 15 of 20 in top position, better separates unrelated topics |
| Threshold cut at 0.30 to remember without being asked | Relevant conversations range from 0.27 to 0.79; extra segment costs little and is ignored by the model |
| Facts and events also in RAM; conversations only in database | Fast response with no conversation limit |
| Learning reads only the user's speech, then the response | Does not delay conversation and page or image text does not enter memory |
| The speaker's name is written here ("do usuário" becomes "de …") | The reader does not need to know who spoke |
| Face recognition only after a "yes", with signature waiting in RAM | Biometric data from another person |
| History (`log`) separated from what is remembered (`talk`) | Audit remains complete and forgotten content does not return to conversation |

**Measurement:** search for conversation with other words, 11 of 11 in top position (`bench_meaning.py`, small sample); `recall_real.py`, 20 of 20.
**Correction:** saving a fact caused pending conversations to be stored without vector (`test_bank.py`); when Lara is in the camera, the response spoke to her, not about her.
🟡 The face shown in conversation has one or two samples; the Faces dashboard registration uses five and recognizes better.
🟡 Slang and nicknames may not be found: "meu bichinho" did not find "Thor".
🟡 Without recognizing who speaks, "minha filha" becomes "filha do usuário", regardless of who it actually is.

## 26/12/2026 · Memory and history in Studio

Origin: user uses only Studio and requested only the best from the Platform.

| Decision | Reason |
|--------|--------|
| Bring `facts.py` rules and the idea of history, not the services | The Platform requires PostgreSQL, Redis, account, and login to achieve the same result |
| No vector database or RAG | Up to 300 short facts: fit in a question or found by keywords. Review whether to turn into a document library |
| The model interprets the request in a fixed format; the server decides and saves | Understands "não gosto mais de…" without dozens of rules |
| Consults the model only when speech matches a memory request | Common questions maintain same speed |
| History goes to the model only when the question refers to the past | Cost and privacy |
| A single isolated image does not create a visit; up to 45 seconds without seeing is the same visit | Misleading detector and people exiting the frame |
| Conversations disabled by default | There are other residents |

**Measurement:** `recall_real.py` 12 of 12 conversations; saving and correction in about 1 second.
🟡 Password filter is by words: a code without the word "senha" passes.
🟡 Deletion does not reach backup copies of the volume.
