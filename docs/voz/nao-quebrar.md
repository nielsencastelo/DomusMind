# Não quebrar

🟢 Coberto por `backend/tests/test_home.py`; as telas, por `tests/cx/check_browser.py` e `check_home.py`.

| Invariante | Por quê | Teste |
|---|---|---|
| O vocabulário tem só nomes de cômodos, aparelhos e câmeras | Pessoas, memórias e eventos não entram na transcrição | `test_transcription_receives_only_names_of_the_house` |
| Silêncio e ruído dão texto vazio | O modelo inventa frases, que virariam comando ou memória | idem; `tests/bench/bench_voice.py` |
| O atalho exige a frase inteira e um único cômodo cadastrado | "Não apague a luz da sala" não pode apagar | `test_shortcut_wants_the_whole_sentence_and_one_known_room` |
| O atalho respeita o modo de consulta e as permissões | Mesmo caminho das outras ações | `test_known_light_command_needs_no_model` |
| Voz e rosto não identificam nem autorizam ninguém | Podem ser imitados | `test_two_people_and_a_shared_terminal` |
| WebSocket confere a identidade a cada mensagem e fecha com 1008 | Revogar vale na hora | `check_browser.py`, `check_home.py` |
