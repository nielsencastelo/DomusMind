# Não quebrar

Tudo abaixo é 🟢, coberto por `backend/tests/test_history.py`. Verificação: `bash tests/run_wsl.sh` no WSL.

| Invariante | Por quê | Teste |
|---|---|---|
| Desligado por padrão; desligado, a fonte nem é contatada | Consentimento | `test_off_never_contacts_the_source` |
| Só leitura (`GET`) e só na rede local | Privacidade | `test_only_reads_and_drops_names_and_descriptions`, `test_local_addresses` |
| `sub_label`, placa e descrição do Frigate nunca são gravados | Podem ter nomes ou texto malicioso | idem |
| Todo filtro começa pela casa e pelas áreas de quem pergunta | Isolamento | `test_plan_scenario`, `test_terminal_sees_only_its_areas` |
| Área proibida e inexistente dão a mesma resposta | Não revelar cômodos | idem |
| Tela, pergunta e conversa usam `history.py` | Nunca mostram coisas diferentes | `test_plan_scenario`, `test_chat_uses_the_same_history` |
| "Nenhum evento" só com cobertura completa | Fonte fora do ar não é ausência | `test_coverage`, `test_source_offline` |
| Cobertura só cresce com leituras seguidas de câmera ativa | Não supor o que não foi visto | `test_coverage` |
| Um evento por casa, fonte e ID; revisão atualiza | Reenvio e atraso são comuns | `test_duplicate_revision_late_and_false_positive` |
| Início incluído, fim excluído | Sem repetir nem perder na fronteira | `test_boundaries_and_pages` |
| Nada anterior a `since` entra; apagar move `since` | Apagado não volta | `test_erase_disable_and_retention` |
| Desligar durante uma leitura descarta o que foi lido | Desligou, parou | `test_disabled_during_a_read_saves_nothing` |
| A resposta é por regras e não vai ao modelo nem à conversa salva | A conversa vira memória, que pode ir à nuvem | `test_chat_uses_the_same_history` |
| Período que não sei calcular vira pergunta | Não responder sobre outro horário | `test_intervals` |
| Fonte sintética e relógio fixo só com `ENV=test` | Dado falso em casa real | `test_synthetic_only_with_env_test` |
