# Não quebrar

Tudo abaixo é 🟢, coberto por `backend/tests/test_home.py` em PostgreSQL real, com o Home Assistant simulado no HTTP.
Verificação: `bash tests/run_wsl.sh` no WSL.

| Invariante | Por quê | Teste |
|---|---|---|
| Nenhuma rota de sugestão aciona aparelho; `executed` é sempre `false` | Aprovar não é executar | `test_dawn_proposal_from_simulation_to_export` |
| O leitor do Home Assistant só faz `GET` e só em endereço local | O token dele também permite escrever | idem; `tests/cx/check_home.py` |
| A sugestão vem só do cadastro de luzes, nunca de texto de câmera, histórico, memória ou modelo | Texto observado não pode comandar | `test_text_seen_by_the_camera_never_controls_anything` |
| Política: só acender ou apagar luz cadastrada, ao nascer ou pôr do sol | Fechaduras, alarmes e afins ficam fora | `test_policy_blocks_anything_but_registered_lights` |
| Decidir, simular e exportar exigem a versão atual | Não aprovar o que mudou | `test_stale_changed_expired_rejected_and_forbidden` |
| Aprovar duas vezes não tem segundo efeito | Clique duplo | `test_dawn_proposal_…`, `check_home.py` |
| O YAML exportado tem `initial_state: false` | A pessoa revisa antes | idem |
| Sem ninguém que consentiu, a casa não é lida | Consentimento | `test_nothing_is_read_without_consent` |
| "Ligada desde" só conta leituras com menos de 5 minutos entre si | Não afirmar o que não foi visto | `test_long_light_needs_continuous_reading_and_alerts_once`, `test_offline_never_claims_…` |
| O resumo dos avisos só usa modelo da rede local, qualquer que seja a cadeia de provedores | Avisos contam a rotina da casa | `test_summary_only_uses_a_local_model` |
| Silêncio, limite diário, sem repetição e só a própria casa | Não incomodar nem vazar | `test_person_quiet_limit_repeat_and_other_home` |
