# Never Break

Everything below is 🟢, covered by `studio/test_speakers.py`; the screen by `tests/panel/check_panel.py`. Verification: `bash tests/run_wsl.sh` in WSL.

| Invariant | Why | Test |
|---------|-----|------|
| Default state is off; when off, no voice is processed | Consent | `test_off_by_default_changes_nothing` |
| Recognized voice does not grant any permissions for disabled options and does not skip confirmation | Voice recording and imitation deceive the model | `test_voice_gives_no_permission` |
| With a registered voice and the lock enabled (default), speech from an unrecognized person does not reach devices, cameras, internet, routines, memory, or enrollments. The conversation is isolated and no home data is shared | Only the owner can issue commands | `server.py:obeys`, `guest_reply` · `test_only_a_registered_voice_gives_orders` |
| Rejection comes from the server. The model only converses: it does not receive images or tools, and if it claims to have done something, the statement is replaced | "I am the owner" cannot convince anyone | same |
| Without a registered voice, or via text on the screen, nothing changes | Anyone typing has already entered the code | same |
| Routes exist only on the screen, never on the voice bridge | An Echo would say who is at home | `test_only_the_panel_reaches_voices` |
| Enrollment requires `consent: true` and stays on the computer | Biometric data | `test_enroll_needs_consent_and_stays_home`, `check_panel.py` |
| Only encrypted signatures on disk, never actual recordings | Privacy | same |
| Low similarity, or two people who look similar, is treated as unknown | Swapping people is worse than not recognizing | `test_doubt_is_unknown` |
| Little speech does not trigger "I don't recognize" | That would be a false conclusion | `test_who_is_talking_never_uses_the_model` |
| "Who is speaking?" has a fixed response, outside the conversation memory | The model would invent it | same |
| The name is sent only to Gemini with `cloud_name`, or if everything is local | Authorizing audio does not mean authorizing identity | `test_name_goes_to_gemini_only_with_permission` |
| Responses with unauthorized names come with `private` and are spoken by the browser | The Gemini voice would receive the name | same |
| Face and voice from different names: no one is named | The person speaking may not be the one shown | `test_face_and_voice_that_disagree_name_nobody` |
| Voice recognition failure does not block transcription | Optional feature | `test_failure_does_not_block_the_conversation` |
| Deleting, renaming, or turning off clears the conversation memory | The name cannot remain | `test_delete_and_wrong_key` |
| Logs and reports contain no names | Privacy | `test_report_and_logs_have_no_people` |
| Leaving the screen turns off the microphone and discards recordings | Privacy | `check_panel.py` |
