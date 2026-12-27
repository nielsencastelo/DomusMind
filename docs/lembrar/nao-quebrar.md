# Never Break

Verification: `test_recall.py`, `test_bank.py`, `check_panel.py`. All 🟢, except where marked.

| Invariant | Reason | Test |
|--------|--------|------|
| Learning independently reads only the person's speech, never responses, images, or pages | Foreign text cannot become memory | `test_learns_from_statements_and_replaces_what_changed` |
| With learning disabled, nothing becomes memory without explicit request or "yes" | Trust | `test_only_keeps_what_was_asked_and_survives_restart` |
| The model only claims it stored memory if it actually stored it (`recall.CLAIM`) | Observed with real Gemini | `test_model_cannot_claim_and_secrets_stay_out`, `test_noted_is_true_when_it_learned` |
| A face is only recorded after "yes"; changing topic cancels it | Consent | `test_introduced_person_is_known_in_another_conversation`, `test_introduction_without_consent_or_clear_face` |
| Correcting or deleting clears the ongoing conversation and remembered content | The model would otherwise repeat what was deleted | `test_correct_and_forget_leave_no_trace`, `test_forget_wipe_and_retention` |
| The model never reads the audit log (`log`) | It retains only what was forgotten | `test_every_dialogue_is_recorded_for_review` |
| Passwords and rejected conversations do not enter the history | Privacy | `test_record_skips_secrets_and_refused_conversations` |
| Personal memory and conversations only appear when the person is recognized | Separate residents | `test_personal_memory_needs_the_person`, `test_conversations_of_a_known_person_stay_with_them` |
| A mismatch between face and voice counts as unknown | Prevent person switching | `test_speakers.py` |
| House history names only reach Google with explicit authorization | Privacy | `test_names_only_reach_google_with_permission` |
| Periods without camera are stated, never turned into "nothing happened" | Avoid fabrication | `test_history_says_when_nobody_was_watching` |
| Text, names, and words are never readable in the database | A database copy without the key does not reveal house life | `test_text_is_encrypted_and_survives_reopening` |
| Without database, Studio functions normally and does not lose new conversations | A closed Docker container cannot shut down the house | `test_database_offline_and_back`, `test_reconnects_and_reports_offline` |
| Wrong key does not delete or save anything | Recovery | `test_wrong_key_keeps_everything` |
| `diary` only changes in the main loop; `to_thread` only applies to `open`, `history`, and vectors | A record would be lost during recording | — 🟡 |
| Conversations go to the database with vector; those left out are completed by `reindex` | Without it, meaning search fails to find them | `test_missing_meanings_are_filled_later` |
