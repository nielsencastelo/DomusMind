# Invariants

Everything below is 🟢, covered by a test, unless noted. Verification: `bash tests/run_wsl.sh` in WSL.

| Invariant | Why | Where · test |
|---|---|---|
| The dashboard never uses `confirm()`, `prompt()` or `alert()`; deleting goes through `confirmBox`, with focus on **Cancel** | Accidental deletion; the test treats a browser box as an error | `dialog.js` · `check_panel.py:check_windows` |
| Editing a camera with a blank password keeps the saved one | The camera would stop opening | `ui.js:editCamera`, `server.py:save_camera` · same |
| A new file in `studio/web` goes into the list in `server.py:asset`, and Studio must be restarted | The screen would load without it | `check_panel.py` |
| The old files are moved only after the database returns the same content | Losing registrations | `drawers.py:bring` · `test_settings_live_in_the_bank` |
| Without the database, Studio does not open empty | People would register everything again over the existing data | `drawers.py:open` · same |
| `.env` does not undo changes made in the dashboard, and the alert about an invalid line does not repeat its content | Surprises and an exposed password | `seed.py` · `test_seed.py` |
| A module that stores registrations uses `place(name)`, and the name is listed in `drawers.NAMES` | The data would stay out of the database | `server.py` 🟡 |
| One connection per Yoosee, shared by everything, with a 3 s rest; `DESCRIBE` is never sent before `SETUP` | The camera stops responding or refuses | `yoosee.py`, `server.py:capture` · `test_yoosee.py` |
| The version in the footer comes from `VERSION`, which goes up with every change | It tells the user what is running | `server.py:index` · `check_panel.py` |
| **Home cameras** only turns on with a click; after that, the browser remembers. Leaving Home stops the images | Privacy | `wall.js` · `check_panel.py` |
| When searching several cameras, a person seen on another camera is not taken for the speaker, and a camera that did not respond is mentioned | It would confuse people or give false reassurance | `server.py:panel_reply` · `test_knows_where_to_look` |
| A camera that is off the network is discarded before `rtsp_lock` | It would block the others | `server.py:reachable` · `test_studio.py` |
| `POST /voice` v1 keeps `action`, `device` (64 hex) and `speech` | The Lambda and YAML depend on it | `server.py:listen` · `test_studio.py` |
| Do not change or remove assertions in `test_studio.py` | It is the 1.0 reference | — |
| A blank secret keeps its value; `__DELETE__` erases it; nothing is returned in plain text | Do not lose or expose credentials | `server.py:update` · `test_encryption` |
| An image only goes to Gemini with `allow_cloud`, and by voice also with the terminal's permission | Privacy | `server.py:generate` · `test_cloud_permission`, `test_gemini_simulated` |
| An Ollama failure does not call Gemini | Privacy | `test_ollama_failure_does_not_fall_back` |
| Strict local mode blocks external URLs; all outbound traffic goes through `request`, except speech (`pcm`), which makes the same check in `google_voice` | No hidden transmission | `server.py:request` · `test_strict_local_has_no_external_call` |
| The migration keeps the original in `settings.v1.bak` before writing | Version 1.0 rejects new fields | `store.py:load` · `test_store.py`, `tests/upgrade_rollback.sh` |
| `POST /settings` does not change cameras, terminals or entities | An old form would delete registrations | `server.py:update` · `test_registry_survives_settings_and_hides_secrets` |
| Refusal by terminal or camera happens before the capture | Privacy | `find_terminal`, `resolve_camera` · `test_untrusted_origin_never_captures` |
| A camera that was named but does not exist is never replaced by another | An answer about the wrong place | `policy.py:unknown_place` · `test_never_substitutes_camera` |
| Text read in an image triggers nothing | Prevents injected actions | `policy.py:decide` · `test_text_in_image_runs_nothing` |
| The test button in Automation only operates `input_boolean` | Do not operate the house during a test | `entity_test` · `test_panel_only_tests_virtual_entities` |
| Repeating the `request_id` causes no new capture or action | Resending is common with voice | `tasks.py` · `test_slow_repeated_and_expired` |
| Logs and report contain no questions, answers, URLs or names | Privacy | `record`, `report` · `test_logs_and_report_have_no_private_data` |
| The component uses the real `device_id` and never another device's | Do not lend permissions | `conversation.py:_origin` · `test_origin_comes_from_assist` |
| The component does not call `async_converse` | Prevents recursion into the agent itself | `conversation.py` · `test_native_commands_without_recursion` |
| Ollama receives `think: false` when the model supports reasoning | Otherwise the answer comes back empty | `generate` · `test_text_only_and_thinking_models` |
| The first-use notice only changes the model; the rest of the configuration stays the same | Do not lose the camera or permissions | `ui.js:firstUse` · `check_panel.py` |
| `/speak` and `/listen` only work with the Gemini voice selected and strict local mode off; they do not exist on the bridge | Audio does not leave without a choice | `server.py:google_voice` · `test_talk_speech_and_hearing` |
| Ending the conversation or closing the image turns off the microphone, and every microphone in the house | Privacy | `ui.js:talkEnd` · `check_panel.py` (ending by voice) |
| Changing screens does **not** end the conversation: a fixed bar stays with the status, "Stop talking", "Back" and "End". If it ends on another screen, the camera also turns off | User request; and an open microphone is never left without notice | `ui.js:talkBar`, `talkEnd` · `check_panel.py:check_talk_over` |
| Its speech can be interrupted by voice, button or Esc; noise only pauses it, and its own voice coming back through the microphone never becomes a command | Long answers held people up; the echo would operate devices | `ui.js:sayAndListen`, `server.py:cut_in` · `test_talking_over_stops_but_echo_does_not` |
| `/live` opens one connection per camera, with any number of viewers, and releases it 5 s after the last request | A camera on with nobody watching; too many connections bring the camera down | `server.py:Live` · `test_live_camera` |
| A network camera image is sent with `view`, and the model is told that the speaker may not be in it | It would confuse people | `server.py:panel_reply` · `test_knows_which_cameras_it_has` |
| In the dashboard, only two things operate devices: the `policy.panel` rules or the request read by `chat.plan`. In both cases, only a registered device, with an action and with `allow_actions` | The model chooses from a closed list; the server decides | `server.py:panel_device`, `panel_request` · `test_panel_controls_registered_devices`, `test_chat.py` |
| The request reader receives only the person's speech and the replies about devices: never an image, a web page or another model answer | Text on a sign or website cannot trigger anything | `chat.py:request_text` · `test_reader_never_sees_image_or_answers` |
| Negation, conditions, times and doors are blocked on the server, whatever the model says; gates, pumps and the like require confirmation and are left out of "everything" | A model error must not move or heat anything | `chat.py:plan` · `test_locks_do_not_depend_on_the_model` |
| New text on screen or on the server gets a line in `i18n.js` | Otherwise it appears in Portuguese for everyone | `check_panel.py` |
| In local mode, no speech, photo, answer or name leaves Studio; if a component is missing, it explains instead of using the cloud | It is what the mode promises | `server.py:local_mode` · `test_local.py` |
| Leaving local mode restores text, vision, voice and the lock as they were | The Gemini configuration belongs to the person | `mode_change` · `test_switch_and_back_keeps_every_choice` |
| The model never confirms an action: after a command that was not understood, the sentence is replaced by "I haven't operated anything yet" | The person would leave thinking it was on | `server.py:CLAIM` · `test_spoken_orders_and_no_false_claims` |
| Internet lookups require the permission to be checked, in the dashboard and with Gemini; page text never becomes an action, because commands follow rules | Cost and instructions hidden in websites | `web_access.py`, `generate` · `test_web.py` |
| A command only acts if every spoken word belongs to a single authorized device; a room alone, two targets or an extra word do not act | Do not turn on the wrong device | `policy.py:resolve_action`, `fits` · `test_long_names_from_home_assistant` |
| "Não", "don't", "no", "como", "how" never become a command | Do not act by mistake | `idiomas.py` · `test_devices_in_english_and_spanish` |
| The `INICIAR` token only travels after the `#` and disappears from the address | It must not reach logs or history | `ui.js` · `check_panel.py` |
| The token stays only in the tab's `sessionStorage`, never in `localStorage`; signing out, closing the tab or a rejected token erases it | Reloading does not ask again, and another tab or person cannot find it | `ui.js` · `check_panel.py` |
| 🟡 A single process, without multiple workers | State in RAM | `server.py:main` |
| The microphone that heard the request only chooses between equal devices; it authorizes nothing, and a gate or pump never results from this guess | Speaking nearby is not permission | `server.py:panel_device` · `test_place_chooses_between_equals` |
| The RTSP transport option applies to the whole process: it only changes inside `rtsp_lock` | Cameras read at the same time would interfere with each other | `server.py:camera` 🟡 |
| Home only turns on the webcam or microphone with a click or with the "when the dashboard opens" option checked; leaving the screen turns them off. Exceptions: a voice conversation in progress, with the fixed bar, and the watch of an active routine, with its notice always visible | Privacy | `meet.js` · `check_panel.py` |
| The name of the previous speaker does not reach the answer given to someone who was not recognized | Confusing people | `server.py:without_names` · `test_name_does_not_pass_to_the_next_person` |
| The greeting does not store the name in the browser or send it to Google without authorization | Privacy | same |

Faces and voices have their own lists: [faces](../rostos/nao-quebrar.md) and [voices](../vozes/nao-quebrar.md).
