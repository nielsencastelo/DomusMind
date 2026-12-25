# Não quebrar

Tudo abaixo é 🟢, coberto por `backend/tests/test_auth.py` e `test_migration.py`. Verificação: `bash tests/run_wsl.sh` no WSL.

| Invariante | Por quê | Onde · teste |
|---|---|---|
| Rota sem regra em `RULES` exige administrador | Rota nova nasce fechada | `auth.py:level` · `test_every_route_is_closed_without_identity` |
| Pessoa comum e terminal alcançam só a lista conferida | Configuração, memória e senhas ficam com quem administra | `test_member_and_terminal_reach_only_their_routes` |
| `/auth`, `/events`, `/facts`, `/proposals` e `/alerts` exigem identidade mesmo com `AUTH_REQUIRED=false` | Nada pessoal nasce aberto | `test_off_keeps_old_routes_open_and_new_ones_closed` |
| Com `false`, as rotas antigas não mudam | Compatibilidade | idem e `test_voice_routes.py` |
| Banco fora do ar responde 503, nunca libera | Falha fechada | `identify` · `test_database_failure_closes_the_door` |
| O banco guarda só hash de senha (scrypt) e de token | Vazamento do banco não dá acesso | `test_login_session_and_logout` |
| Sem conta nem senha padrão; contas só pelo servidor | Ninguém da rede toma a casa no primeiro uso | `accounts.py` |
| Cookie `HttpOnly`, `SameSite=Strict` e com origem conferida | Outro site não usa a sessão | `allowed_origin` · `test_other_sites_cannot_use_the_cookie` |
| O `session_id` da conversa é combinado com a identidade | Adivinhá-lo não abre conversa alheia | `own_session` · `test_conversations_are_separate_…` |
| Terminal nunca recebe memória guardada | Aparelho compartilhado | `no_memory` · idem |
| Só admin vê endereço e senha de câmera | A API os devolvia a todos | `_hide_credentials` · `test_member_never_sees_camera_credentials` |
| O WebSocket confere a identidade a cada mensagem | Sessão revogada para na hora | `tests/cx/check_home.py` |
| Trocar senha ou desativar encerra as sessões | Acesso revogável | `test_expired_disabled_and_changed_password` |
| A migração 004 sobe e desce sem tocar nos dados antigos | Reversão | `test_migration.py`, PostgreSQL real |
