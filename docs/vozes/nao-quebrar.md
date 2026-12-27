# Invariants

Everything below is 🟢, covered by `studio/test_speakers.py`; the screen, by `tests/panel/check_panel.py`. Verification: `bash tests/run_wsl.sh` in WSL.

| Invariant | Why | Test |
|---------|-----|------|
| Off by default; when off, no voice is analyzed | Consent | `test_off_by_default_changes_nothing` |
| A recognized voice does not unlock anything turned off in the options, nor does it skip confirmation | Recordings and imitations fool the model | `test_voice_gives_no_permission` |
| With a registered voice and the lock on (default), speech from anyone not recognized does not reach devices, cameras, internet, routines, memory, or enrollments. The conversation is separate and has no household data | Only the owner gives orders | `server.py:obeys`, `guest_reply` · `test_only_a_registered_voice_gives_orders` |
| The refusal comes from the server. The model only chats: it does not receive images or tools, and if it says it did something, the sentence is replaced | "I am the owner" must not convince anyone | same |
| Without a registered voice, or via text in the dashboard, nothing changes | Whoever is typing has already signed in with the code | same |
| The routes exist only on the dashboard, never on the voice bridge | An Echo would say who is at home | `test_only_the_panel_reaches_voices` |
| Enrollment requires `consent: true` and does not leave the computer | Biometric data | `test_enroll_needs_consent_and_stays_home`, `check_panel.py` |
| Only encrypted signatures on disk, never recordings | Privacy | same |
| Low similarity, or two people who sound alike, means unknown | Mixing people up is worse than not recognizing them | `test_doubt_is_unknown` |
| Too little speech does not become "I don't recognize you" | It would be a false conclusion | `test_who_is_talking_never_uses_the_model` |
| "Who is speaking?" has a fixed response, outside the conversation memory | The model would make it up | same |
| The name only goes to Gemini with `cloud_name`, or if everything is local | Authorizing audio is not authorizing identity | `test_name_goes_to_gemini_only_with_permission` |
| A response with an unauthorized name comes with `private` and is spoken by the browser | The Gemini voice would receive the name | same |
| Face and voice with different names: no one is named | The person speaking may not be the one on camera | `test_face_and_voice_that_disagree_name_nobody` |
| Voice recognition failure does not block transcription | Optional feature | `test_failure_does_not_block_the_conversation` |
| Deleting, renaming, or turning off clears the conversation memory | The name must not remain | `test_delete_and_wrong_key` |
| Logs and reports contain no names | Privacy | `test_report_and_logs_have_no_people` |
| Leaving the screen turns off the microphone and discards recordings | Privacy | `check_panel.py` |
