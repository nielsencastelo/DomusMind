# Invariants

Everything below is 🟢, covered by `studio/test_faces.py`. Verification: `bash tests/run_wsl.sh` in WSL.

| Invariant | Why | Where · Test |
|---------|-----|-------------|
| Disabled by default; when disabled, no face is searched for and "who am I?" goes to the model as before | Consent | `Data.enabled`, `panel_face` · `test_off_by_default_changes_nothing` |
| A face does not unlock any permission, data, or action | A printed photo fools the model | `server.py:ask` · `test_face_gives_no_permission` |
| The routes exist only on the dashboard, never on the voice bridge | An Echo would say who is at home | `test_only_the_panel_reaches_faces` |
| Enrollment requires `consent: true` | Biometric data | `FaceEnroll` · `test_enroll_needs_consent_and_identifies` |
| Only encrypted signatures on disk, never photos; no route returns the signatures | Privacy | `Person`, `face_state` · `test_file_is_encrypted_…` |
| `faces.bin` separate from `settings.bin` | Version 1.1.0 rejects unknown fields and would not open | `Book` · `test_file_is_encrypted_…` |
| Wrong key: Studio opens, the file remains intact, and only "delete all" removes it | Do not lose the enrollments | `Book.commit` · `test_wrong_key_keeps_file_and_studio_opens` |
| The name only goes to the model if text **and** vision are both local, or with `cloud_name` | Conversation memory is shared by both | `name_allowed` · `test_name_goes_to_gemini_only_with_permission`, `test_name_stays_when_any_model_is_remote` |
| "Who am I?" has a fixed response and stays out of the conversation memory | The model would make it up; the memory may go to Gemini | `panel_face` · `test_who_am_i_never_uses_the_model` |
| Doubt between two people, or low similarity, means unknown | Mixing people up is worse than not recognizing them | `Book.match` · `test_doubt_is_unknown` |
| Deleting, renaming, or disabling clears the conversation memory | The name must not remain | `face_change` · `test_delete_forgets_everywhere` |
| "Enroll" and "forget my face" only open the screen | A voice or another person cannot save or delete | `panel_face`, `faces.intent` · `test_phrases` |
| Recognition failure does not block the response | Optional feature | `who_speaks` · `test_failure_does_not_block_the_answer` |
| Logs and report without names | Privacy | `test_report_and_logs_have_no_people` |
