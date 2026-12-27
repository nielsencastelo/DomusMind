# Não quebrar

Tudo abaixo é 🟢, coberto por teste, salvo indicação. Verificação: `bash tests/run_wsl.sh` no WSL.

| Invariante | Por quê | Onde · teste |
|---|---|---|
| Os arquivos antigos só saem do lugar depois de o banco devolver o mesmo conteúdo | Perder cadastros | `drawers.py:bring` · `test_settings_live_in_the_bank` |
| Sem banco, o Studio não abre vazio | A pessoa cadastraria por cima | `drawers.py:open` · idem |
| O `.env` não desfaz o que foi mudado no painel, e o aviso de linha errada não repete o conteúdo | Surpresa e senha exposta | `seed.py` · `test_seed.py` |
| Módulo que grava cadastro usa `place(nome)`, e o nome entra em `drawers.NAMES` | Ficaria fora do banco | `server.py` 🟡 |
| Uma conexão por Yoosee, dividida por todos, com 3 s de descanso; `DESCRIBE` nunca vai antes de `SETUP` | A câmera para de responder ou recusa | `yoosee.py`, `server.py:capture` · `test_yoosee.py` |
| A versão do rodapé vem de `VERSION`, que sobe a cada mudança | É como o usuário sabe o que está rodando | `server.py:index` · `check_panel.py` |
| **Câmeras da casa** só liga por clique; depois, o navegador lembra. Sair da Central para as imagens | Privacidade | `wall.js` · `check_panel.py` |
| Ao procurar em várias câmeras, quem é visto em outra não é tomado por quem fala, e câmera sem resposta é citada | Trocaria a pessoa ou daria falsa segurança | `server.py:panel_reply` · `test_knows_where_to_look` |
| Câmera fora da rede é descartada antes de `rtsp_lock` | Travaria as outras | `server.py:reachable` · `test_studio.py` |
| `POST /voice` v1 mantém `action`, `device` (64 hex) e `speech` | Lambda e YAML dependem dele | `server.py:listen` · `test_studio.py` |
| Não alterar nem remover asserções de `test_studio.py` | É a referência da 1.0 | — |
| Segredo em branco mantém o valor; `__DELETE__` apaga; nada volta em texto claro | Não perder nem expor credenciais | `server.py:update` · `test_encryption` |
| Imagem só vai ao Gemini com `allow_cloud`, e por voz também com a permissão do terminal | Privacidade | `server.py:generate` · `test_cloud_permission`, `test_gemini_simulated` |
| Falha do Ollama não chama o Gemini | Privacidade | `test_ollama_failure_does_not_fall_back` |
| Modo local estrito bloqueia URL externa; toda saída passa por `request`, exceto a voz (`pcm`), que confere o mesmo em `google_voice` | Nenhum envio escondido | `server.py:request` · `test_strict_local_has_no_external_call` |
| A migração guarda o original em `settings.v1.bak` antes de gravar | A 1.0 rejeita campos novos | `store.py:load` · `test_store.py`, `tests/upgrade_rollback.sh` |
| `POST /settings` não altera câmeras, terminais nem entidades | Um formulário antigo apagaria cadastros | `server.py:update` · `test_registry_survives_settings_and_hides_secrets` |
| Recusa por terminal ou câmera ocorre antes da captura | Privacidade | `find_terminal`, `resolve_camera` · `test_untrusted_origin_never_captures` |
| Câmera citada e inexistente nunca é trocada por outra | Resposta sobre o lugar errado | `policy.py:unknown_place` · `test_never_substitutes_camera` |
| Texto lido na imagem não aciona nada | Evita ação injetada | `policy.py:decide` · `test_text_in_image_runs_nothing` |
| O botão de teste em Automação só aciona `input_boolean` | Não operar a casa em teste | `entity_test` · `test_panel_only_tests_virtual_entities` |
| Repetir o `request_id` não gera nova captura nem ação | Reenvio é comum em voz | `tasks.py` · `test_slow_repeated_and_expired` |
| Logs e relatório sem perguntas, respostas, URLs ou nomes | Privacidade | `record`, `report` · `test_logs_and_report_have_no_private_data` |
| O componente usa o `device_id` real e nunca o de outro aparelho | Não emprestar permissão | `conversation.py:_origin` · `test_origin_comes_from_assist` |
| O componente não chama `async_converse` | Evita recursão no próprio agente | `conversation.py` · `test_native_commands_without_recursion` |
| Ollama recebe `think: false` quando o modelo tem raciocínio | Sem isso a resposta sai vazia | `generate` · `test_text_only_and_thinking_models` |
| O aviso de primeiro uso muda só o modelo; o resto da configuração fica igual | Não perder câmera nem permissões | `ui.js:firstUse` · `check_panel.py` |
| `/speak` e `/listen` só funcionam com a voz Gemini escolhida e sem modo local estrito; não existem na ponte | Áudio não sai sem escolha | `server.py:google_voice` · `test_talk_speech_and_hearing` |
| Encerrar a conversa ou fechar a imagem desliga o microfone, e todos os microfones da casa | Privacidade | `ui.js:talkEnd` · `check_panel.py` (encerrar por voz) |
| Trocar de tela **não** encerra a conversa: fica a barra fixa com o estado, "Parar de falar", "Voltar" e "Encerrar". Se ela termina em outra tela, a câmera também desliga | Pedido do usuário; e microfone aberto nunca fica sem aviso | `ui.js:talkBar`, `talkEnd` · `check_panel.py:check_talk_over` |
| A fala dele pode ser interrompida por voz, botão ou Esc; barulho só pausa, e a própria voz dele voltando pelo microfone nunca vira ordem | Resposta longa prendia a pessoa; o eco acionaria aparelhos | `ui.js:sayAndListen`, `server.py:cut_in` · `test_talking_over_stops_but_echo_does_not` |
| `/live` abre uma conexão por câmera, sem limite de quem vê, e a solta 5 s depois do último pedido | Câmera ligada sem ninguém ver; conexões demais derrubam a câmera | `server.py:Live` · `test_live_camera` |
| Imagem de câmera de rede vai com `view`, e o modelo é avisado de que quem fala pode não estar nela | Trocaria a pessoa | `server.py:panel_reply` · `test_knows_which_cameras_it_has` |
| No painel, só acionam: as regras de `policy.panel` ou o pedido lido por `chat.plan`. Nos dois, só aparelho cadastrado, com ação e com `allow_actions` | O modelo escolhe em uma lista fechada; quem decide é o servidor | `server.py:panel_device`, `panel_request` · `test_panel_controls_registered_devices`, `test_chat.py` |
| Quem lê os pedidos recebe só a fala da pessoa e as respostas sobre aparelhos: nunca imagem, página da internet ou outra resposta do modelo | Texto em uma placa ou site não pode acionar | `chat.py:request_text` · `test_reader_never_sees_image_or_answers` |
| Negação, condição, horário e portas são barrados no servidor, diga o modelo o que disser; portão, bomba e afins pedem confirmação e ficam fora de "tudo" | Erro do modelo não pode mover ou aquecer algo | `chat.py:plan` · `test_locks_do_not_depend_on_the_model` |
| Texto novo na tela ou no servidor ganha linha em `i18n.js` | Senão aparece em português para todos | `check_panel.py` |
| No modo local, nenhuma fala, foto, resposta ou nome sai do Studio; faltando uma peça, ele explica em vez de usar a nuvem | É a promessa do modo | `server.py:local_mode` · `test_local.py` |
| Sair do modo local devolve texto, visão, voz e trava como estavam | A configuração do Gemini é da pessoa | `mode_change` · `test_switch_and_back_keeps_every_choice` |
| O modelo nunca confirma um acionamento: depois de uma ordem não entendida, a frase é trocada por "ainda não acionei nada" | A pessoa sairia achando que ligou | `server.py:CLAIM` · `test_spoken_orders_and_no_false_claims` |
| Consulta à internet só com a permissão marcada, no painel e com o Gemini; texto de página nunca vira ação, pois as ordens são por regras | Custo e instrução escondida em site | `web_access.py`, `generate` · `test_web.py` |
| Ordem só aciona se todas as palavras ditas forem de um único aparelho autorizado; só o cômodo, dois alvos ou palavra a mais não acionam | Não ligar o aparelho errado | `policy.py:resolve_action`, `fits` · `test_long_names_from_home_assistant` |
| "Não", "don't", "no", "como", "how" nunca viram ordem | Não acionar por engano | `idiomas.py` · `test_devices_in_english_and_spanish` |
| O token do `INICIAR` só vai após o `#` e some do endereço | Não ir a log nem a histórico | `ui.js` · `check_panel.py` |
| O token fica só no `sessionStorage` da aba, nunca no `localStorage`; sair, fechar a aba ou token recusado o apagam | Recarregar não pede de novo, e outra aba ou pessoa não o encontra | `ui.js` · `check_panel.py` |
| 🟡 Um processo só, sem vários workers | Estado em RAM | `server.py:main` |
| O microfone que ouviu só escolhe entre aparelhos iguais; não autoriza nada, e portão ou bomba nunca saem desse palpite | Falar perto não é permissão | `server.py:panel_device` · `test_place_chooses_between_equals` |
| A opção de transporte RTSP é do processo inteiro: só muda dentro de `rtsp_lock` | Câmeras lidas ao mesmo tempo se atrapalhariam | `server.py:camera` 🟡 |
| A Central só liga webcam ou microfone por clique ou com "ao abrir o painel" marcado; sair da tela os desliga. Exceções: a conversa por voz em andamento, com a barra fixa, e a vigilância de uma rotina ligada, com o aviso "De olho" sempre visível | Privacidade | `meet.js` · `check_panel.py` |
| O nome de quem falou antes não chega à resposta de quem não foi reconhecido | Trocar pessoas | `server.py:without_names` · `test_name_does_not_pass_to_the_next_person` |
| A saudação não guarda o nome no navegador nem o envia ao Google sem autorização | Privacidade | idem |

Rosto e voz têm listas próprias: [rostos](../rostos/nao-quebrar.md) e [vozes](../vozes/nao-quebrar.md).
