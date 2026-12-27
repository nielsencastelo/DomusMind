# Never Break

Everything below is 🟢, covered by `studio/test_faces.py`. Verification: `bash tests/run_wsl.sh` in WSL.

| Invariant | Why | Where · Test |
|---------|-----|-------------|
| Disabled by default; disabled, no face is searched and "who am I?" goes to the model as before | Consent | `Data.enabled`, `panel_face` · `test_off_by_default_changes_nothing` |
| Face does not grant permission, data, or action | A printed photo fools the model | `server.py:ask` · `test_face_gives_no_permission` |
| Routes exist only in the panel, never in the voice bridge | An Echo would say who's at home | `test_only_the_panel_reaches_faces` |
| Enrollment requires `consent: true` | Biometric data | `FaceEnroll` · `test_enroll_needs_consent_and_identifies` |
| Only encrypted signatures on disk, never photos; signatures never leave any route | Privacy | `Person`, `face_state` · `test_file_is_encrypted_…` |
| `faces.bin` separated from `settings.bin` | Version 1.1.0 rejects unknown field and won't open | `Book` · `test_file_is_encrypted_…` |
| Wrong key: Studio opens, the file remains intact, and only "delete everything" removes it | Never lose the enrollment | `Book.commit` · `test_wrong_key_keeps_file_and_studio_opens` |
| Name only goes to the model if both text and vision are local, or with `cloud_name` | Conversation memory is shared between both | `name_allowed` · `test_name_goes_to_gemini_only_with_permission`, `test_name_stays_when_any_model_is_remote` |
| "Who am I?" has a fixed response and stays outside conversation memory | The model would invent; memory could go to Gemini | `panel_face` · `test_who_am_i_never_uses_the_model` |
| Doubt between two people, or low similarity, is unknown | Switching people is worse than not recognizing | `Book.match` · `test_doubt_is_unknown` |
| Delete, rename, or disable clears conversation memory | The name cannot remain | `face_change` · `test_delete_forgets_everywhere` |
| "Enroll" and "forget my face" only open the screen | Voice or another person does not record or delete | `panel_face`, `faces.intent` · `test_phrases` |
| Recognition failure does not block the response | Optional feature | `who_speaks` · `test_failure_does_not_block_the_answer` |
| Logs and reports without names | Privacy | `test_report_and_logs_have_no_people` |
