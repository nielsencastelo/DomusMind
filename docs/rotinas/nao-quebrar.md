# Não quebrar

Verificação: `test_routines.py` e `tests/panel/check_panel.py`. Tudo 🟢, salvo indicação.

| Invariante | Por quê | Onde · teste |
|---|---|---|
| Vigiar a câmera pede um sim antes de começar | Privacidade | `next_step` · `test_watch_created_by_talking` |
| Sem rotina de câmera ligada, nenhuma câmera é aberta nem consultada | Privacidade | `poll`, `routines.js:sync` · `test_webcam_frames_and_limits` |
| Trocar de câmera não conta como sair | Alarme falso | `Presence` · `test_moving_between_cameras_is_not_leaving` |
| Câmera que parou é avisada e nunca vira "a pessoa saiu" | Falha não é ausência | `test_blind_camera_is_said_and_never_taken_as_leaving` |
| Uma saída gera um aviso só | Repetição faz ignorar o alarme | `test_leaving_alerts_once_and_needs_time` |
| Só diz o nome de quem teve o rosto reconhecido. "Qualquer pessoa" não leva nome | Não afirmar o que não sabe | `next_step`, `routines.js:edit` · `test_unknown_face_offers_anyone` |
| Rotina só usa aparelho autorizado, e nunca portão, bomba ou aquecedor | Ninguém está olhando quando ela roda | `check_plan` · `test_orders_for_later` |
| O modelo não promete vigiar ou lembrar sem rotina salva | A pessoa confiaria em um aviso que não existe | `server.py:PROMISE` · `test_model_cannot_promise_what_was_not_saved` |
| `SCHEMA` sem opção vazia em `enum` | O Gemini recusa o pedido inteiro, e nenhuma rotina é criada | mesmo teste |
| `routines.bin` é cifrado e separado de `settings.bin` | Voltar a versão continua possível | `routines.py:Book` |
