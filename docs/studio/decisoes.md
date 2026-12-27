# Decisões

## 27/12/2026 · 1.5.0 · Cadastros no PostgreSQL e ponto de partida no `.env`

Origem: pedido do usuário. **Muda** a regra anterior de cadastros em arquivos, e a de que o Studio abre sem o banco. Uso em [banco.md](banco.md).

| Decisão | Por quê |
|---|---|
| Cada arquivo virou uma linha de `settings`; `drawers.py` imita um `Path` | Os módulos não sabem onde gravam, e os testes seguem em arquivos |
| O conteúdo continua cifrado no banco | Quem copiar o banco não lê senhas nem rostos |
| Sem banco, não abre | Começar vazio faria parecer que tudo sumiu, e a pessoa cadastraria por cima |
| `.env` cadastra só linha nova ou mudada | O que se muda no painel não pode ser desfeito ao reiniciar |
| No WSL, o `.env` é lido, não executado | Nome de câmera com espaço e barra viraria comando |
| Sistema novo só mostra a etapa que falta | Pedido do usuário: quem recebe o sistema precisa cadastrar |
| A marca preenche o caminho do vídeo, no painel e no `.env` | É a parte mais difícil para quem configura |

**Efeito:** no computador do usuário, 7 cadastros levados e conferidos, com as três câmeras ao vivo. Em bancos descartáveis, com o `.env` preenchido voltaram as três câmeras e a chave; vazio, pediu IA e câmera.
🟢 `test_seed.py`, `test_bank.py`, `check_panel.py`.

## 27/12/2026 · 1.4.0 · Yoosee: ponte para um defeito da câmera

Origem: duas câmeras do usuário, com a conexão NVR ligada e a senha certa, não abriam. Programa interno 37.0.14.

| Medido nas duas | Consequência |
|---|---|
| Todo `DESCRIBE` com senha, certa ou errada, recebe `400 Bad Request` | VLC, ffmpeg e OpenCV não abrem |
| `SETUP` e `PLAY` diretos, em conexão nova e sem senha, entregam H.264 por TCP | `yoosee.py` faz isso e se apresenta ao OpenCV como uma câmera comum, só em `127.0.0.1` |
| Conexão logo após a anterior não responde: 1 de 8. Com 3 s de descanso: 8 de 8 | Uma conexão por câmera, com descanso; tela, conversa e rotinas dividem a mesma |

- Se a ponte não servir, vale o caminho comum, por UDP e depois TCP.
- O mesmo defeito foi relatado no projeto [YooFree](https://github.com/Wennington123/YooFree/issues/3), de onde veio a ordem dos pedidos.
- ⚠ A câmera entrega o vídeo sem conferir a senha a quem estiver na mesma rede. É dela, não do Domus.

**Efeito:** 6 de 6 aberturas, em 3 a 6 s, e 5 a 9 quadros por segundo. 🟢 `test_yoosee.py`. 🔴 Câmeras que mandam H.265 não foram testadas.

## 27/12/2026 · 1.3.0 · Uma aba para cada câmera, e fim das vozes na entrada

Origem: uso real. As câmeras novas ficavam escondidas em uma lista, dentro da aba "Hikvision". E, ao entrar, várias vozes falavam das câmeras.

| Decisão | Por quê |
|---|---|
| Cada câmera cadastrada é uma aba, ao lado da webcam; clicar já mostra a imagem ao vivo | A pessoa esperava o mesmo uso da webcam |
| Se a câmera não abre, o motivo fica escrito no lugar da imagem | O aviso passageiro sumia |
| Trocar de aba de câmera no meio da conversa não a encerra | A conversa passa a ver pela nova |

As vozes eram avisos de rotina: veja [rotinas](../rotinas/decisoes.md). 🟢 `check_panel.py`.

## 27/12/2026 · 1.2.0 · Todas as câmeras ao vivo, e o Domus sabe onde olhar

Origem: pedido do usuário: ver cada câmera na tela e falar "olha o quintal", ou nada dizer e ele procurar, como quem cuida de um sistema de segurança.

| Decisão | Por quê |
|---|---|
| Em **Central**, **Câmeras da casa** mostra todas ao vivo, por clique; o navegador lembra a escolha | Nenhuma câmera abre sozinha na primeira vez |
| A fala diz onde olhar: nome ou cômodo, mesmo mal transcrito ("quinta" vira Quintal); sem lugar, o Domus decide se precisa procurar em todas | Não exige frase certa |
| Todas as imagens vão juntas ao modelo, cada uma com o nome da câmera | Uma resposta só, dizendo onde viu |
| Se a busca for demorar, ele avisa antes e entrega a resposta depois | Silêncio parece defeito |
| Câmera que não aceita conexão em 2 s é pulada, e a resposta diz qual não respondeu | Uma câmera desligada atrasava todas |
| O rodapé mostra a versão do servidor, sempre em três números | Pedido do usuário: a versão sobe a cada mudança. Novidade sobe o número do meio; ajuste, o último |

**Medição** com o Gemini: escolha de onde olhar, 100 de 100 falas. Com imagens geradas, achou o cachorro na câmera certa em 3 a 4 s e disse que não havia quando não havia.

🟢 `test_knows_where_to_look`, `test_says_when_the_search_will_take_time`, `check_panel.py`. 🔴 Falta testar com duas câmeras reais juntas.

## 27/12/2026 · Modelo próprio para transcrever

Origem: o usuário relatou palavras erradas. **Muda** a escolha do `gemini-3.5-flash-lite` para transcrever, abaixo.

| | `gemini-3.5-flash-lite` (antes) | `gemini-transcribe-1` (agora) |
|---|---|---|
| Frases de casa, voz sintética com ruído: perfeitas | 44 de 69 | 52 de 69 |
| Palavras erradas nessas frases | 9,0% | 4,1% |
| Palavras erradas, 40 gravações de pessoas lendo, com ruído | 27,4% | 25,2% |
| Tempo típico, frases de casa | 1,5 s | 1,1 s |
| Silêncio | não inventou | não inventou |

- Os nomes de aparelhos, cômodos e câmeras vão como vocabulário, e os três idiomas como dica.
- Ele não segue instruções. Por isso, quem fala por cima da voz do Domus ainda é ouvido pelo Lite, que sabe ignorar o eco.
- Se ele falhar, o Lite ouve a mesma fala: a conversa não para.
- 🟡 Custo tabelado de cerca de US$ 0,19 por hora de fala, na [página de preços](https://ai.google.dev/gemini-api/docs/pricing) em 27/12/2026.

🟢 `test_transcriber_and_its_fallback`. 🔴 Falta medir com a voz e o microfone do usuário.

## 26/12/2026 · Câmera de rede ao vivo e conversa que não prende

Origem: uso real do painel. O nome da câmera era mal transcrito, ele dizia não ter acesso a ela, não parava de falar e a conversa caía ao trocar de tela.

| Decisão | Por quê |
|---|---|
| A câmera de rede é ativada como a webcam: ao vivo, e a conversa vê por ela | Antes só tirava um quadro por clique, e a conversa ligava sempre a webcam |
| O painel pede um quadro atrás do outro em `/live` | O navegador não abre RTSP, e assim o token continua no cabeçalho, fora do endereço |
| Vale a câmera escolhida por último neste navegador; sem escolha, a webcam | Não muda nada para quem só usa a webcam |
| Câmera de rede fora do ar não impede a conversa | Ela segue só por voz, com o aviso |
| Quem precisar de um quadro usa o que já está ao vivo | Evita 1,3 s e outra conexão |
| A transcrição recebe os nomes de aparelhos, cômodos e câmeras | Medição com vozes sintéticas e ruído: acertos de 25 em 43 para 34 em 43; com a instrução nova, 54 em 63 |
| Resposta formada só por nomes da lista é descartada | Em silêncio, o modelo devolvia a própria lista |
| O modelo recebe a lista de câmeras a que tem acesso | Ele dizia não ter acesso |
| A escuta durante a fala mede o eco de cada microfone | Sem isso, a voz dele nas caixas pareceria alguém falando |

🟢 `test_studio.py`, `test_chat.py`, `check_panel.py`; Hikvision DS-2CD3125G0-IS ao vivo nesta rede. 🔴 Interrupção com caixas de som e microfone de verdade.

## 26/12/2026 · Vários microfones e câmeras Yoosee

| Decisão | Por quê |
|---|---|
| Todos os microfones gravam a mesma fala, e fica a do que ouviu melhor em relação ao próprio ruído | A placa de som e a webcam têm volumes diferentes; comparar só o volume escolheria sempre a mesma |
| O principal ganha quando a diferença é menor que 15% | Não ficar trocando à toa |
| O navegador guarda a lista de microfones | O endereço de cada um só vale nele |
| Yoosee é um atalho de RTSP: `/onvif2`, UDP e depois TCP | Relatos dizem que ela só manda vídeo por UDP |

🟢 `test_chat.py`, `check_panel.py` com microfones simulados. 🔴 Falta testar com Focusrite e webcam juntas e com uma Yoosee.
Rotinas: [../rotinas/decisoes.md](../rotinas/decisoes.md). **Muda** "Sem agendamento", abaixo.

## 26/12/2026 · Tudo neste computador

Origem: pedido do usuário para rodar sem a web, mantendo o Gemini como está.

| Decisão | Por quê |
|---|---|
| Uma chave só, que guarda as escolhas e as devolve | Ninguém precisa refazer a configuração do Gemini |
| O estado fica em `local.json`, e `settings.bin` recebe só valores que a versão antiga conhece | Voltar a versão continua possível |
| O modo só vale com `strict_local` e Ollama em texto e visão | A trava de rede é a mesma já testada |
| Whisper `small` e Kokoro no processador | A placa fica para o modelo de conversa |
| `sherpa-onnx` fixado na linha 1.x | A 2.x deixou de falar português com o Kokoro |
| Instalação à parte, `requirements-local.txt` | São 850 MB que quem usa o Gemini não precisa |
| No Ollama, primeiro lê o pedido e só depois responde, e só lê se a fala lembrar aparelhos | Duas chamadas juntas disputavam a mesma placa |
| Sem o modelo configurado, escolhe outro instalado que veja imagens | O padrão `gemma3:4b` não estava instalado |

🟢 `test_local.py`; conversa completa nesta máquina sem uso do Gemini; voz e escuta com a rede cortada. 🔴 Docker não executado e voz humana não testada.
🟡 A visão do `qwen3.5:4b` errou o lado em uma de duas rodadas e o objeto nas duas; o Gemini acertou.

## 26/12/2026 · Uso do Gemini no painel

Origem: o usuário quer economizar e avalia modelos locais. Antes de trocar algo, era preciso saber onde está o gasto.

- **Diagnóstico → Uso do Gemini:** chamadas e tokens por tipo, e pesquisas, no dia e no mês. `usage.py`, em `usage.json`, 31 dias.
- **Só números.** Nenhuma pergunta, resposta ou nome. Um erro ao contar não interrompe a conversa.
- **Sem preço:** varia por modelo, chave e data. 🟡 Conta só este Studio, não outros programas com a mesma chave.
- 🟡 O dia segue o relógio do servidor; no Docker, pode ser UTC.

🟢 `test_usage.py`.

## 26/12/2026 · Conversa de verdade: contexto e pedidos com qualquer palavra

Origem: pedido do usuário. O Domus deve ser um chat fluido, com câmera, internet e aparelhos, que entende pelo contexto e atende.

| Decisão | Por quê |
|---|---|
| Instruções gerais em `chat.py`, e o histórico enviado como diálogo | Regras para cada caso deixavam a conversa burocrática e cega ao contexto |
| Regras primeiro; se não bastarem, o modelo lê o pedido (`panel_request`) | A ordem comum não espera; "dá uma claridade", "a outra" e "apaga tudo" passam a valer |
| **Muda a regra antiga** "o modelo nunca participa dos acionamentos": ele agora escolhe, em lista fechada e só pela fala | Pedido do usuário. As travas ficam no servidor |
| Leitura do pedido e resposta ao mesmo tempo | Não atrasa a conversa |
| Comentário, como "está escuro", vira oferta: "Quer que eu ligue…?" | Não acender sem pedido |
| Sem agendamento: responde que não consegue, em vez de prometer | O modelo prometia apagar "quando você sair" |
| Raciocínio `low` no lugar de `minimal` | Acertou contas que o outro errou, com cerca de 0,35 s a mais |
| Alexa e satélites continuam só com regras | Não mudou o que um Echo pode fazer |

**Medido** em `tests/bench/chat_real.py`, com o Gemini real e a casa simulada: 19 de 19 falas certas em duas rodadas, mediana de 0,9 s nos pedidos e cerca de 1,7 s nas
perguntas com imagem. 🟡 São falas que escrevi, em poucas rodadas: não é garantia para qualquer frase. 🔴 Com o Ollama, a leitura dos pedidos não foi medida.

## 26/12/2026 · Conversa mais direta e sem falsa confirmação

Origem: conversa real do usuário. O Domus falou de privacidade em vez de descrever quem estava ao lado, trocou os lados e disse "Ligando a luz" sem ligar.

| Decisão | Por quê |
|---|---|
| Descrever pessoas (menina, homem, roupa, o que faz) e dizer só "não conheço" quando falta o nome | A instrução antiga, "não identifique pessoas", virava recusa |
| Esquerda e direita são as de quem fala | A câmera vê a pessoa de frente |
| Com mais de um rosto, o modelo recebe quem foi reconhecido e em que lado da imagem, se o nome estiver autorizado | Antes, com duas pessoas, ele não recebia nada |
| "Certo, é, liga a luz" vira ordem (`policy.py:SPOKEN`) | É como se fala; negação e condição continuam bloqueando |
| "Ligou a luz?" consulta o estado | Era lido como conversa |
| Se o modelo disser que acionou algo depois de uma ordem não entendida, a resposta é trocada (`server.py:CLAIM`) | Só as regras acionam; confirmar sem fazer engana |
| A transcrição recebe os nomes de aparelhos e cômodos, com ordem de transcrever tudo, palavra por palavra | "Luz do escritório" virou "luz do hospital". Só com a lista de nomes, "desliga o canal dois" virava "Canal2": medido com 5 frases sintéticas em 3 níveis de ruído |

🟢 `test_spoken_orders_and_no_false_claims`, `test_people_are_described_without_bureaucracy`, `test_several_people_are_named_by_place`.

## 26/12/2026 · Consulta à internet

Origem: o usuário pediu para o Domus consultar o próprio site, e ele não tinha acesso à web.

| Decisão | Por quê |
|---|---|
| Ferramentas do Gemini (`url_context` e `google_search`), em `web_access.py` | Quem abre a página é o Google: o Studio não acessa endereço dito por voz, nem a rede da casa |
| Permissão própria, desligada por padrão, em `web.json` | Pode ter custo; campo novo em `settings.bin` impediria voltar a versão |
| O modelo decide quando buscar | "Quanto é 7 vezes 8" não gera busca |
| Desligada, um pedido de site recebe explicação fixa | Antes o modelo inventava uma desculpa |
| Só no painel | Quem fala por um Echo não ganha a internet junto |

🟢 `test_web.py` e consulta real ao site do usuário. 🟡 Só com o Gemini; o Ollama não navega. 🟡 Páginas que exigem login não abrem.

## 26/12/2026 · Ordem sem o nome completo do aparelho

Origem: caso real. "Liga a luz do meu escritório" era recusado, porque o Home Assistant chama o aparelho de "Interruptor escritório Luz", sem cômodo.

| Decisão | Por quê |
|---|---|
| Sem nome exato, vale o aparelho que contém **todas** as palavras ditas (`policy.py:fits`) | Nomes do Home Assistant são longos |
| Só o lugar não basta: "ligue o escritório" não aciona | Não diz qual aparelho |
| "E", "and" e "y" contam como palavras | "A luz e o canal 2" são dois alvos, e a ordem é recusada |
| Mais de um possível: pergunta, e a resposta pode ser curta ("a luz") | Não adivinhar |

A regra é a mesma no painel e nos terminais. 🟢 `test_long_names_from_home_assistant`, com aparelhos simulados. Leitura do estado conferida no aparelho real;
🔴 o acionamento real ficou para o usuário testar.

## 26/12/2026 · Acesso que sobrevive à recarga

Origem: o painel pedia o `ADMIN_TOKEN` a cada recarga, e a pessoa abria o `studio/.env` toda hora.

- O token fica no `sessionStorage`: vale só na aba. A CSP bloqueia script de fora, o que limita o risco. No computador compartilhado, use **Sair**.
- O campo aceita a linha inteira `ADMIN_TOKEN=…` e explica quando está errado.

## 26/12/2026 · Idioma de quem fala e nomes na memória

Origem: pedido do usuário para o Domus responder a quem fala inglês ou espanhol.

| Decisão | Por quê |
|---|---|
| Idioma detectado por palavras exclusivas de cada um (`idiomas.detect`), sem modelo | Previsível, local e sem outra chamada |
| Frase curta ou duvidosa mantém o idioma da conversa | "Ok" não pode trocar o idioma |
| "Responda em inglês" vale até outro pedido ou até a conversa ficar parada | Serve para quem quer praticar |
| Só a resposta muda; a tela segue o idioma do painel | Trocar a tela a cada frase confunde |
| Nomes cadastrados saem da memória enviada quando quem fala não foi reconhecido | Outra pessoa era chamada pelo nome da anterior |

🟢 `test_languages.py` e `check_panel.py`. 🟡 Só três idiomas: em outro, responde no da conversa. Alexa e Assist não mudaram.

## 26/12/2026 · Saudação na Central

Origem: pedido do usuário para cadastrar rosto e voz logo no início e ser cumprimentado pelo nome.

| Decisão | Por quê |
|---|---|
| Quadro "Domus, sou eu!" na Central, em `web/meet.js` | O cadastro ficava escondido em Visão e Assistente |
| Tenta o rosto; se não reconhecer, a voz | O rosto não pede que a pessoa fale |
| Ao abrir o painel, só com a caixa marcada, e no máximo a cada 30 minutos | Webcam sem pedido invade; repetir a cada recarga incomoda |
| O nome é falado pela voz do computador, salvo autorização do cadastro | A voz do Gemini receberia o nome |
| Com o nome autorizado, toda fala usa a voz do Gemini, inclusive "quem sou eu?" | Pedido do usuário: duas vozes na mesma conversa confundem |
| Botão **Reconhecer só pela voz** | Testar a voz sem o rosto responder antes |
| Voz feminina preferida (`ui.js:pickVoice`) | Pedido do usuário; o Windows listava a masculina primeiro |
| Os testes do painel não usam os alto-falantes | A saudação de teste foi ouvida como se fosse real |

🟢 `check_panel.py`. 🔴 Falta testar com pessoas. Sem nenhum clique na página, o navegador bloqueia a fala e a saudação aparece só escrita.

## 26/12/2026 · Saída de som e execução no WSL

- **Saída de som** no painel, por `AudioContext.setSinkId`: o Windows pode ter uma saída padrão e outra de comunicações. 🟢 `check_panel.py`. 🔴 Não foi ouvido em aparelho físico.
- **Ponte para o Ollama** em vez de `OLLAMA_HOST=0.0.0.0`, que o abriria para a rede da casa.
- **Dados próprios no WSL**, para um teste não alterar a instalação do Docker.

## 25/12/2026 · Três idiomas e primeiros passos

Origem: pedido do usuário para que outras pessoas usem o projeto, com o painel em português, inglês e espanhol.

| Decisão | Por quê |
|---|---|
| Português é a chave do dicionário (`web/i18n.js`), que também traduz as mensagens do servidor | Um só arquivo por texto; sem tradução, aparece o português em vez de um código |
| O idioma do navegador define a tela na primeira visita; escolher outro muda também resposta e voz | Uma só escolha para a pessoa |
| Ordens em inglês e espanhol viram a forma em português (`idiomas.py`) antes das regras | As mesmas proteções valem nos três idiomas |
| `INICIAR` abre o painel com o token após o `#` | Ninguém precisa achar o `.env`; essa parte do endereço não é enviada e é apagada em seguida |
| Senhas geradas dentro do Docker | Dispensa instalar Python |
| Um campo para o Gemini, com autorização separada para fotos | Antes eram seis ajustes; a chave só é salva se o Google aceitar |
| Skill da Alexa só em português | Os outros idiomas exigem modelos e testes próprios |

**Verificado:** `test_devices_in_english_and_spanish`, `test_first_setup_with_gemini` e `check_panel.py`, que procura português em
todas as telas dos outros idiomas. 🟡 As traduções não foram revisadas por falantes nativos.

## 25/12/2026 · Ligar e desligar pela conversa do painel

Origem: o usuário pediu, por voz, para ligar a luz da Sonoff, e o Domus não tinha esse caminho no painel.

| Decisão | Por quê |
|---|---|
| Ordens reconhecidas por regras (`policy.py:panel`), antes do modelo | O modelo e textos na imagem nunca acionam nada |
| Aceita pedidos indiretos ("quero ligar…", "dá pra ligar…"); "não", "como" e "quando" nunca acionam | No uso real, "quero ligar a luz" não era entendido |
| Lembra o último aparelho da conversa e conta ao modelo o que foi feito | "Agora desliga" se perdia; sem contexto, pergunta qual aparelho |
| Exige aparelho cadastrado com ação e a permissão geral | Mesmo critério da ponte de voz |
| Quando não há ligação, a resposta diz o que falta | Antes o modelo improvisava uma resposta |
| Sonoff pelo Home Assistant com SonoffLAN 3.13.3, fixado por SHA-256 | Não troca firmware nem tira o aparelho da Alexa; o código só contata a eWeLink |
| Home Assistant à parte, em `studio/casa`, só em `127.0.0.1` | Não exige o projeto original nem modo privilegiado |

**Verificado:** `test_panel_controls_registered_devices` e Home Assistant 2026.12.3 real com interruptor virtual. A tela de login
da Sonoff abre. **Pendente** 🔴: Sonoff física, que depende do login do usuário. Ela não se anunciou na rede local; o acesso
deve ser pela nuvem da eWeLink.

## 25/12/2026 · Conversa por voz com o Gemini

Origem: pedido do usuário para uma apresentação, com webcam, microfone da câmera e voz natural.

| Decisão | Por quê |
|---|---|
| Turnos: ouvir, transcrever, perguntar e falar | Usa as mesmas rotas e permissões; mostra na tela o que foi entendido |
| Silêncio detectado no navegador | Nada vai ao Google enquanto ninguém fala |
| Microfone fechado para gravação enquanto o Domus fala | Ele não responde a si mesmo |
| Voz transmitida em pedaços | Primeiro som em cerca de 0,6 s; a resposta inteira levava mais de 4 s |
| `gemini-3.5-flash-lite` para transcrever; o modelo de conversa é escolhido no painel | O Lite transcreve em cerca de 1,5 s. A instalação do usuário usa `gemini-3.6-flash`, a pedido |
| Raciocínio mínimo nos modelos Flash 3, só na conversa | Com o `gemini-3.6-flash`, caiu de 2–4,5 s para cerca de 1 s; `test_talk_thinks_less` |
| Prefere o microfone da webcam em uso | É o que o usuário espera; a lista permite trocar |
| Falha da voz do Gemini cai na do navegador, com aviso | A resposta não se perde |

**Verificado:** `test_talk_speech_and_hearing`, `check_panel.py` e conversa com o Gemini real, usando fala e câmera sintéticas:
cerca de 5 s entre o fim da pergunta e a resposta falada.

## 24/12/2026 · Primeiro uso, Ajuda e estado da Alexa

Origem: pedido de melhorias e de um guia da Alexa. No teste real, a instalação nova falhava porque `gemma3:4b` não estava
instalado, e a mensagem não dizia isso.

| Decisão | Por quê |
|---|---|
| A Central oferece os modelos instalados com visão, sem trocar sozinha | A escolha continua do usuário |
| Erro próprio quando o modelo não está instalado | "Retornou 404" não orienta |
| Tela Ajuda com frases, etapas conferidas e cópia do modelo da skill | O usuário não precisa abrir arquivos |
| O agente avisa seu estado ao Studio | O painel não alcança o contêiner do agente |
| "Site da Alexa" só aparece no Diagnóstico após o primeiro aviso | Quem não usa Alexa não vê uma falha falsa |
| `INICIAR.ps1` e `iniciar.sh` ligam o agente se houver `RELAY_URL` | Evita esquecer o segundo arquivo do Compose |
| Webcam pede 1280×720 | 640×480 perdia detalhes; a câmera pode entregar menos |

**Verificado:** `test_missing_model_is_explained`, `test_relay_state_and_alexa_steps`, `check_panel.py` e
[teste com câmera e modelo reais](../voice-1.1/VALIDACAO.md#câmera-e-cadeia-da-alexa-com-modelo-real). 🟡 Os scripts de início
foram conferidos só por sintaxe.

## 24/12/2026 · Studio 1.1

Origem: pedido de implementação da 1.1. Efeito verificado em [VALIDACAO.md](../voice-1.1/VALIDACAO.md).

| Decisão | Por quê |
|---|---|
| Módulos separados só para configuração, gravação, política e tarefas | `server.py` segue como entrada e os testes da 1.0 continuam valendo |
| v2 em rota própria, ao lado da v1 | A Lambda em uso não precisa mudar no mesmo dia |
| Rota, câmera e ação por regras, sem modelo | Previsível e imune a texto em imagem |
| Terminal identificado pela origem, não pelo nome enviado | O nome pode ser copiado; a origem vem do Home Assistant ou da Lambda |
| `ASSIST_TOKEN` separado e opcional | A credencial da Lambda não fala por um satélite; instalações antigas seguem funcionando |
| v1 aceita perguntas locais até o primeiro Echo cadastrado | A atualização não derruba quem já usa a skill |
| Consulta repetida pelo mesmo `request_id` | Dispensa outra rota e evita captura dupla |
| Estado em RAM, sem Redis | Há um só processo; imagens não são gravadas |
| `think: false` no Ollama | O raciocínio consumia o limite e a resposta saía vazia |
| Resposta do componente sem streaming | A ponte só produz texto final |
| Rede do Home Assistant em `compose.ha.yaml` opcional | Quem não usa Home Assistant não precisa da rede |
| Frases da skill sem "entrada" | A câmera pode não ver a entrada |

**Revisão independente**
- Visão pela v1 passou a exigir terminal cadastrado, e excluir o último Echo não reabre o acesso (`alexa_registered`).
- Local citado e desconhecido é recusado. Palavras como "casa", "mesa" e "frente" não contam como cômodo (`policy.py:NOT_PLACE`).
- Terminal simulado não alcança câmera nem dispositivo reais.

**Corrigido durante os testes:** uma origem já cadastrada ainda aparecia como pendente no painel (`server.py:unknown`).

**Pendente:** itens 🔴 de [limitacoes.md](limitacoes.md).
