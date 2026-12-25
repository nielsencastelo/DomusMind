# Não quebrar

Tudo abaixo é 🟢, coberto por `studio/test_faces.py`. Verificação: `bash tests/run_wsl.sh` no WSL.

| Invariante | Por quê | Onde · teste |
|---|---|---|
| Desligado por padrão; desligado, nenhum rosto é procurado e "quem sou eu?" vai ao modelo como antes | Consentimento | `Data.enabled`, `panel_face` · `test_off_by_default_changes_nothing` |
| Rosto não libera permissão, dado nem ação | Uma foto impressa engana o modelo | `server.py:ask` · `test_face_gives_no_permission` |
| As rotas existem só no painel, nunca na ponte de voz | Um Echo diria quem está em casa | `test_only_the_panel_reaches_faces` |
| Cadastro exige `consent: true` | Dado biométrico | `FaceEnroll` · `test_enroll_needs_consent_and_identifies` |
| Só assinaturas cifradas em disco, nunca fotos; assinaturas não saem em nenhuma rota | Privacidade | `Person`, `face_state` · `test_file_is_encrypted_…` |
| `faces.bin` separado de `settings.bin` | A 1.1.0 rejeita campo desconhecido e não abriria | `Book` · `test_file_is_encrypted_…` |
| Chave errada: o Studio abre, o arquivo fica intacto e só "apagar tudo" o remove | Não perder o cadastro | `Book.commit` · `test_wrong_key_keeps_file_and_studio_opens` |
| O nome só vai ao modelo se texto **e** visão forem locais, ou com `cloud_name` | A memória da conversa é comum aos dois | `name_allowed` · `test_name_goes_to_gemini_only_with_permission`, `test_name_stays_when_any_model_is_remote` |
| "Quem sou eu?" tem resposta fixa e fica fora da memória da conversa | O modelo inventaria; a memória pode ir ao Gemini | `panel_face` · `test_who_am_i_never_uses_the_model` |
| Dúvida entre duas pessoas, ou semelhança baixa, é desconhecido | Trocar pessoas é pior que não reconhecer | `Book.match` · `test_doubt_is_unknown` |
| Apagar, renomear ou desligar limpa a memória da conversa | O nome não pode sobrar | `face_change` · `test_delete_forgets_everywhere` |
| "Cadastre" e "esqueça meu rosto" só abrem a tela | Voz ou outra pessoa não grava nem apaga | `panel_face`, `faces.intent` · `test_phrases` |
| Falha do reconhecimento não impede a resposta | Recurso opcional | `who_speaks` · `test_failure_does_not_block_the_answer` |
| Logs e relatório sem nomes | Privacidade | `test_report_and_logs_have_no_people` |
