# Não quebrar

Verificação: `bash tests/run_wsl.sh` e `bash tests/kinghost/implantacao.sh`, no WSL. Tudo 🟢, salvo indicação.

| Invariante | Por quê | Onde · teste |
|---|---|---|
| Só pacotes em Python puro no servidor | Os sistemas dividem o Apache; `cryptography` pode falhar ali e afetar os outros sites | `requirements.txt` · `implantacao.sh` |
| 🟡 `domus.wsgi` e `env_domus` próprios; nada em `lagoanova` ou `nazaapp` | Não derrubar outros clientes | `domus.wsgi` |
| Código compatível com Python 3.8+ | Versão do servidor desconhecida; a suíte usa 3.9 | todos |
| Todo pedido em `/alexa/` tem a assinatura da Amazon conferida antes de ler o conteúdo | O endereço é público | `assinatura.py` · `test_forged_requests`, `test_bad_chains` |
| O certificado só é buscado em `s3.amazonaws.com/echo.api/` | Impede usar o site para acessar outros lugares | `endereco` · `test_only_amazon_address` |
| Horário com até 150 s de diferença e ID da skill conferido | Evita repetição e outra skill | `views.py:alexa` · `test_old_or_other_skill` |
| Cada pergunta vai para casa uma vez só | Evita foto dupla | `views.py:buscar` · `test_question_goes_once_and_returns` |
| Senha em `X-Domus-Token`, não em `Authorization` | O Apache costuma descartar o segundo | `views.py:_casa` · `test_home_password` |
| A decisão final sobre câmera e terminal é do Studio | O site não conhece as permissões | `test_completo.py` |
| Logs sem pergunta, resposta ou código do aparelho | Privacidade | `views.py`, `relay_agent.py` |
| `/alexa/` nunca aceita pedido sem assinatura, nem em teste; `simular` é só linha de comando | O endereço é público | `simular.py` · `test_forged_requests`, `test_simulated_question` |
| `.env` fora da imagem Docker | Não vazar senhas | `kinghost/.dockerignore` |
| O agente informa ao Studio só o estado (`ok`, `refused`, `offline`), com `VOICE_TOKEN` | O painel mostra a conexão sem expor endereço nem conteúdo | `relay_agent.py:tell`, `server.py:relay_state` · `test_relay_state_and_alexa_steps` |
| Resposta em menos de 8 s | Limite da Alexa | `ESPERA` · `test_completo.py` |
