# Não quebrar

Verificação: `test_recall.py`, `test_bank.py`, `check_panel.py`. Tudo 🟢, menos onde marcado.

| Invariante | Por quê | Teste |
|---|---|---|
| Aprender sozinho lê só a fala da pessoa, nunca resposta, imagem ou página | Texto alheio não pode virar memória | `test_learns_from_statements_and_replaces_what_changed` |
| Com o aprendizado desligado, nada vira memória sem pedido ou "sim" | Confiança | `test_only_keeps_what_was_asked_and_survives_restart` |
| O modelo só diz que guardou se guardou (`recall.CLAIM`) | Acontecia com o Gemini real | `test_model_cannot_claim_and_secrets_stay_out`, `test_noted_is_true_when_it_learned` |
| Rosto só é gravado depois do "sim"; mudar de assunto cancela | Consentimento | `test_introduced_person_is_known_in_another_conversation`, `test_introduction_without_consent_or_clear_face` |
| Corrigir ou apagar limpa a conversa em andamento e as lembradas | O modelo repetiria o que foi apagado | `test_correct_and_forget_leave_no_trace`, `test_forget_wipe_and_retention` |
| O modelo nunca lê o histórico de auditoria (`log`) | Ele guarda o que foi esquecido | `test_every_dialogue_is_recorded_for_review` |
| Senha e conversa recusada não entram no histórico | Privacidade | `test_record_skips_secrets_and_refused_conversations` |
| Memória e conversa pessoal não aparecem sem reconhecer a pessoa | Separar moradores | `test_personal_memory_needs_the_person`, `test_conversations_of_a_known_person_stay_with_them` |
| Rosto e voz em desacordo contam como desconhecido | Não trocar pessoas | `test_speakers.py` |
| Nomes do histórico da casa só vão ao Google com autorização | Privacidade | `test_names_only_reach_google_with_permission` |
| Período sem câmera é dito, nunca virado em "nada aconteceu" | Não inventar | `test_history_says_when_nobody_was_watching` |
| Texto, nomes e palavras nunca ficam legíveis no banco | Cópia do banco sem a chave não conta a vida da casa | `test_text_is_encrypted_and_survives_reopening` |
| Sem banco, o Studio funciona e não perde as conversas novas | Docker fechado não pode parar a casa | `test_database_offline_and_back`, `test_reconnects_and_reports_offline` |
| Chave errada não apaga nem grava nada | Recuperação | `test_wrong_key_keeps_everything` |
| `diary` só muda no laço principal; `to_thread` só para `open`, `history` e vetores | Um registro se perderia no meio da gravação | — 🟡 |
| Conversa vai ao banco com vetor; a que ficar sem é completada por `reindex` | Sem ele a busca por sentido não a acha | `test_missing_meanings_are_filled_later` |
