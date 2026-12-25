# Não quebrar

Tudo abaixo é 🟢, coberto por `backend/tests/test_facts.py` em PostgreSQL real. Verificação: `bash tests/run_wsl.sh` no WSL.

| Invariante | Por quê | Teste |
|---|---|---|
| Memória pessoal só aparece para quem criou, nem para o administrador | Privacidade | `test_two_people_and_a_shared_terminal` |
| Terminal não lê memória nenhuma | Aparelho compartilhado; voz não identifica a pessoa | idem |
| Só entra na pergunta se **todos** os provedores da cadeia forem locais (`LLMRouter.stays_home`) | Uma falha do modelo local mandaria o texto à nuvem | `test_reaches_only_a_local_model_and_only_the_owner` |
| Resposta que usou memória é marcada, e o histórico marcado não vai a provedor de nuvem | A resposta repete o conteúdo da memória | idem |
| Corrigir ou apagar remove também o embedding, as conversas marcadas e a sessão no Redis | O texto antigo voltaria pela conversa | `test_changed_or_erased_leaves_no_trace` |
| Memória apagada enquanto o modelo responde não é salva na conversa | Corrida entre as duas coisas | `test_erased_while_the_model_was_answering` |
| O embedding é calculado só no Ollama local; sem ele, busca por palavras | Sem saída para a nuvem | `RAGService.embed_local` |
| Com mais de uma candidata, a correção não altera nada e pergunta | Não corrigir a errada | `test_ambiguous_correction_changes_nothing` |
| Senha, PIN, código e token são recusados | O cofre não é aqui | `test_versions_validity_expiry_secrets_and_limit` |
| Editar exige a versão atual | Duas telas abertas | idem |
| Compartilhar exige `confirm_shared` | Consentimento | `tests/cx/check_home.py` |
| Com acesso ligado, conversas não viram memória comum | Misturaria pessoas | `test_conversations_with_accounts_do_not_become_common_memory` |
| Apagar a conta apaga as memórias dela | Exclusão completa | `test_deleted_account_takes_its_facts` |
