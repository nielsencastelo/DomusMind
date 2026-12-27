# Não quebrar

Verificação: `test_routines.py` e `tests/panel/check_panel.py`. Tudo 🟢, salvo indicação.

| Invariante | Por quê | Onde · teste |
|---|---|---|
| O alarme que repete é só para `alert`; câmera parada é dita uma vez | Várias vozes ao entrar | `routines.js:poll` · `check_panel.py` |
| Só uma janela do painel fala os avisos | Vozes sobrepostas | `routines.js:take` 🟡 |
| Sair e aparecer são só de pessoas; bicho, veículo e objeto são `sees` | Avisaria por qualquer pessoa | `ASK` (`about`) · `routines_real.py` |
| O que passa depressa é olhado ao primeiro movimento e confirmado na mesma foto | Já teria ido embora | `look_for` · `test_what_passes_quickly_is_caught_at_once` |
| Só vigia por ordem da pessoa. Pedido direto já é a ordem; se ela só pensou alto (`sure` falso), pergunta antes | Autonomia sem ligar câmera por engano | `next_step` · `test_watch_created_by_talking`, `test_thinking_aloud_asks_first` |
| Ao criar rotina de ver algo com o Gemini, a resposta diz que as imagens vão para ele | Privacidade | `keep_plan`, `sends` · `test_scene_created_by_talking_says_where_the_picture_goes` |
| Quem lê o pedido recebe a conversa, as rotinas, a última tratada e o rascunho, mas nunca o texto do modelo | Entender "muda para 10"; e uma página ou imagem não pode criar rotina | `request_text` · `test_conversation_is_followed` |
| O prompt não tem o caso do usuário como exemplo; os pedidos de `routines_real.py` não aparecem nele | O teste mede se ela entende, não se decorou | `ASK` |
| Rascunho sobrevive a "Domus" e a outro assunto, por 3 falas; depois de outro assunto, "sim" não o salva | A conversa real perdia o pedido | `routine_request` · `test_other_subjects_pass_and_draft_waits` |
| Apagar uma é na hora e tem "desfaz"; apagar várias pede um sim | Fala mal ouvida não pode perder tudo | `drop_plans` · `test_deleting_several_asks_once` |
| Rotinas ficam na ordem de criação, igual na tela e para o modelo | "Apaga a primeira" | `Book.save` · `routines_real.py` |
| Ver algo precisa de duas confirmações, avisa uma vez e diz quando não consegue conferir | Alarme falso e confiança | `Scene`, `look_for` · `test_scene_warns_once_when_it_becomes_true`, `test_scene_that_cannot_be_checked_is_said` |
| Em sair e aparecer, "me avisa" é o alarme insistente | Virou uma frase só quando `sees` foi criado | `ASK` · `routines_real.py` |
| Em `sees`, o modelo de visão recebe um estado, nunca uma ação | Uma foto não mostra movimento: a rotina nunca avisaria | `server.py:visible` · `test_an_action_is_checked_by_its_result` |
| A conversa só explica um aviso, ou a falta dele, pela última olhada registrada | Ela inventava motivos | `server.py:looks_note` · idem |
| Sem rotina de câmera ligada, nenhuma câmera é aberta nem consultada | Privacidade | `poll`, `routines.js:sync` · `test_webcam_frames_and_limits` |
| Trocar de câmera não conta como sair | Alarme falso | `Presence` · `test_moving_between_cameras_is_not_leaving` |
| Câmera que parou é avisada e nunca vira "a pessoa saiu" | Falha não é ausência | `test_blind_camera_is_said_and_never_taken_as_leaving` |
| Uma saída gera um aviso só | Repetição faz ignorar o alarme | `test_leaving_alerts_once_and_needs_time` |
| Só diz o nome de quem teve o rosto reconhecido. "Qualquer pessoa" não leva nome | Não afirmar o que não sabe | `next_step`, `routines.js:edit` · `test_unknown_face_is_told_not_asked` |
| Rotina só usa aparelho autorizado, e nunca portão, bomba ou aquecedor | Ninguém está olhando quando ela roda | `check_plan` · `test_orders_for_later` |
| O modelo não promete vigiar nem diz que ajustou sem rotina salva; ele recebe o estado verdadeiro | Disse "ajustado para 10 segundos" sem haver rotina | `PROMISE`, `ADJUSTED`, `routine_note` · `test_model_cannot_promise_what_was_not_saved` |
| `SCHEMA` sem opção vazia em `enum` | O Gemini recusa o pedido inteiro, e nenhuma rotina é criada | mesmo teste |
| `routines.bin` é cifrado e separado de `settings.bin`, hoje como linhas do banco | Um cadastro com erro não derruba o outro | `routines.py:Book` |
