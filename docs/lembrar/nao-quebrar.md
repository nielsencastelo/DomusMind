# Não quebrar

Verificação: `test_recall.py`, `check_panel.py`. Tudo 🟢.

| Invariante | Por quê | Teste |
|---|---|---|
| Nada vira memória sem pedido ou um "sim" | Confiança | `test_only_keeps_what_was_asked_and_survives_restart` |
| O modelo nunca diz que guardou sem ter guardado (`recall.CLAIM`) | Acontecia com o Gemini real: "Anotado!" | `test_model_cannot_claim_and_secrets_stay_out` |
| Corrigir ou apagar limpa também a conversa em andamento e as guardadas que repetiam o fato | O modelo repetiria o que foi apagado | `test_correct_and_forget_leave_no_trace` |
| Memória pessoal não aparece nem pode ser apagada por voz sem reconhecer a pessoa | Separar moradores | `test_personal_memory_needs_the_person` |
| Rosto e voz em desacordo contam como desconhecido | Não trocar pessoas | `who_asks` 🟡 |
| Quem interpreta o pedido recebe só a fala e as memórias visíveis, nunca imagem ou página | Texto alheio não pode mandar guardar | `memory_request` 🟡 |
| Nomes do histórico só vão ao Google com a autorização de rosto e de voz | Privacidade | `test_names_only_reach_google_with_permission` |
| Período sem câmera é dito, nunca virado em "nada aconteceu" | Não inventar | `test_history_says_when_nobody_was_watching` |
| Conversas só são guardadas se ligadas; desligar apaga | Privacidade | `test_conversations_are_opt_in_and_can_be_refused` |
| `diary` só muda no laço principal do servidor, sem `to_thread` | Um evento se perderia no meio da gravação | — 🟡 |
