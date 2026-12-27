# Invariants

Verification: `test_routines.py` and `tests/panel/check_panel.py`. Everything is 🟢 unless noted.

| Invariant | Why | Where · test |
|---|---|---|
| Only `alert` repeats its alarm; a stopped camera is mentioned once | Several voices on sign-in | `routines.js:poll` · `check_panel.py` |
| Only one dashboard window speaks the alerts | Overlapping voices | `routines.js:take` 🟡 |
| Leaving and appearing are for people only; animals, vehicles and objects use `sees` | It would alert for any person | `ASK` (`about`) · `routines_real.py` |
| Anything that passes quickly is checked at the first movement and confirmed on the same picture | It would already be gone | `look_for` · `test_what_passes_quickly_is_caught_at_once` |
| It only watches when a person orders it. A direct request is the order; if the person was only thinking aloud (`sure` is false), it asks first | Autonomy without turning a camera on by mistake | `next_step` · `test_watch_created_by_talking`, `test_thinking_aloud_asks_first` |
| When a routine that looks for something is created with Gemini, the reply says that the images go to Gemini | Privacy | `keep_plan`, `sends` · `test_scene_created_by_talking_says_where_the_picture_goes` |
| The request reader receives the conversation, the routines, the last one discussed and the draft, but never the model's text | To understand "change it to 10"; and a page or image cannot create a routine | `request_text` · `test_conversation_is_followed` |
| The prompt does not contain the user's case as an example; the requests in `routines_real.py` do not appear in it | The test measures understanding, not memorization | `ASK` |
| A draft survives "Domus" and a change of subject for 3 utterances; after another subject, "yes" does not save it | The real conversation lost the request | `routine_request` · `test_other_subjects_pass_and_draft_waits` |
| Deleting one routine is immediate and can be undone; deleting several requires a yes | Misheard speech must not lose everything | `drop_plans` · `test_deleting_several_asks_once` |
| Routines stay in creation order, the same on screen and for the model | "Delete the first one" | `Book.save` · `routines_real.py` |
| Seeing something requires two confirmations, alerts once and says when it cannot check | False alarms and trust | `Scene`, `look_for` · `test_scene_warns_once_when_it_becomes_true`, `test_scene_that_cannot_be_checked_is_said` |
| For leaving and appearing, "let me know" means the insistent alarm | It became a single sentence when `sees` was created | `ASK` · `routines_real.py` |
| In `sees`, the vision model receives a state, never an action | A picture does not show movement: the routine would never alert | `server.py:visible` · `test_an_action_is_checked_by_its_result` |
| The conversation explains an alert, or its absence, only from the last recorded look | It invented reasons | `server.py:looks_note` · same |
| With no camera routine on, no camera is opened or queried | Privacy | `poll`, `routines.js:sync` · `test_webcam_frames_and_limits` |
| Moving to another camera does not count as leaving | False alarm | `Presence` · `test_moving_between_cameras_is_not_leaving` |
| A stopped camera is reported and never becomes "the person left" | A failure is not an absence | `test_blind_camera_is_said_and_never_taken_as_leaving` |
| One departure generates a single alert | Repetition makes people ignore the alarm | `test_leaving_alerts_once_and_needs_time` |
| It only names someone whose face was recognized. "Anyone" carries no name | Never claim what it does not know | `next_step`, `routines.js:edit` · `test_unknown_face_is_told_not_asked` |
| A routine only uses authorized devices, and never a gate, pump or heater | Nobody is watching when it runs | `check_plan` · `test_orders_for_later` |
| The model does not promise to watch or claim an adjustment without a saved routine; it receives the true state | It said "set to 10 seconds" with no routine in place | `PROMISE`, `ADJUSTED`, `routine_note` · `test_model_cannot_promise_what_was_not_saved` |
| `SCHEMA` has no empty option in `enum` | Gemini rejects the whole request, and no routine is created | same test |
| `routines.bin` is encrypted and separate from `settings.bin`; both are now rows in the database | An error in one does not bring down the other | `routines.py:Book` |
