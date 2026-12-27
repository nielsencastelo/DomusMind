# Invariants

Verification: `test_recall.py`, `test_bank.py`, `check_panel.py`. All 🟢, except where marked.

| Invariant | Reason | Test |
|--------|--------|------|
| Learning on its own reads only the person's speech, never a response, image, or page | Someone else's text must not become memory | `test_learns_from_statements_and_replaces_what_changed` |
| With learning disabled, nothing becomes memory without a request or a "yes" | Trust | `test_only_keeps_what_was_asked_and_survives_restart` |
| The model only says it stored something if it did (`recall.CLAIM`) | It happened with the real Gemini | `test_model_cannot_claim_and_secrets_stay_out`, `test_noted_is_true_when_it_learned` |
| A face is only saved after the "yes"; changing the subject cancels it | Consent | `test_introduced_person_is_known_in_another_conversation`, `test_introduction_without_consent_or_clear_face` |
| Correcting or deleting clears the ongoing conversation and the recalled ones | The model would repeat what was deleted | `test_correct_and_forget_leave_no_trace`, `test_forget_wipe_and_retention` |
| The model never reads the audit history (`log`) | It keeps what was forgotten | `test_every_dialogue_is_recorded_for_review` |
| Passwords and refused conversations do not enter the history | Privacy | `test_record_skips_secrets_and_refused_conversations` |
| Personal memories and conversations do not appear unless the person is recognized | Keep residents separate | `test_personal_memory_needs_the_person`, `test_conversations_of_a_known_person_stay_with_them` |
| A face and voice that disagree count as unknown | Do not mix people up | `test_speakers.py` |
| Names from the house history only go to Google with authorization | Privacy | `test_names_only_reach_google_with_permission` |
| A period without camera is stated, never turned into "nothing happened" | Do not make things up | `test_history_says_when_nobody_was_watching` |
| Text, names, and words are never readable in the database | A copy of the database without the key does not reveal the life of the house | `test_text_is_encrypted_and_survives_reopening` |
| Without the database, Studio works and does not lose new conversations | Docker being closed must not stop the house | `test_database_offline_and_back`, `test_reconnects_and_reports_offline` |
| The wrong key does not delete or save anything | Recovery | `test_wrong_key_keeps_everything` |
| `diary` only changes in the main loop; `to_thread` only for `open`, `history`, and vectors | A record would be lost in the middle of a save | — 🟡 |
| Conversations go to the database with a vector; any left without one are completed by `reindex` | Without it, search by meaning does not find them | `test_missing_meanings_are_filled_later` |
