# Não quebrar

Tudo abaixo é 🟢, coberto por `studio/test_speakers.py`; a tela, por `tests/panel/check_panel.py`. Verificação: `bash tests/run_wsl.sh` no WSL.

| Invariante | Por quê | Teste |
|---|---|---|
| Desligado por padrão; desligado, nenhuma voz é analisada | Consentimento | `test_off_by_default_changes_nothing` |
| Voz reconhecida não libera nada que esteja desligado nas opções nem dispensa confirmação | Gravação e imitação enganam o modelo | `test_voice_gives_no_permission` |
| Com voz cadastrada e a trava ligada (padrão), fala de quem não é reconhecido não chega a aparelhos, câmeras, internet, rotinas, memória nem cadastros. A conversa é separada e sem dados da casa | Só o dono manda | `server.py:obeys`, `guest_reply` · `test_only_a_registered_voice_gives_orders` |
| A recusa é do servidor. O modelo só conversa: não recebe imagem nem ferramentas, e se disser que fez algo a frase é trocada | "Eu sou o dono" não pode convencer ninguém | idem |
| Sem voz cadastrada, ou por texto no painel, nada muda | Quem digita já entrou com o código | idem |
| As rotas existem só no painel, nunca na ponte de voz | Um Echo diria quem está em casa | `test_only_the_panel_reaches_voices` |
| Cadastro exige `consent: true` e não sai do computador | Dado biométrico | `test_enroll_needs_consent_and_stays_home`, `check_panel.py` |
| Só assinaturas cifradas em disco, nunca gravações | Privacidade | idem |
| Semelhança baixa, ou duas pessoas parecidas, é desconhecido | Trocar pessoas é pior que não reconhecer | `test_doubt_is_unknown` |
| Pouca fala não vira "não reconheço" | Seria uma conclusão falsa | `test_who_is_talking_never_uses_the_model` |
| "Quem está falando?" tem resposta fixa, fora da memória da conversa | O modelo inventaria | idem |
| O nome só vai ao Gemini com `cloud_name`, ou se tudo for local | Autorizar áudio não é autorizar identidade | `test_name_goes_to_gemini_only_with_permission` |
| Resposta com nome não autorizado vem com `private` e é falada pelo navegador | A voz do Gemini receberia o nome | idem |
| Rosto e voz de nomes diferentes: ninguém é nomeado | Quem fala pode não ser quem aparece | `test_face_and_voice_that_disagree_name_nobody` |
| Falha do reconhecimento não impede a transcrição | Recurso opcional | `test_failure_does_not_block_the_conversation` |
| Apagar, renomear ou desligar limpa a memória da conversa | O nome não pode sobrar | `test_delete_and_wrong_key` |
| Logs e relatório sem nomes | Privacidade | `test_report_and_logs_have_no_people` |
| Sair da tela desliga o microfone e descarta as gravações | Privacidade | `check_panel.py` |
