# Decisões

## 27/12/2026 · 1.3.0 · Câmera parada não é alarme

Origem: uso real. Duas câmeras fora da rede disparavam, cada uma, o alarme que repete a cada 12 s por até 5 minutos, em todas as janelas abertas.

| Situação | Antes | Agora |
|---|---|---|
| Câmera que funcionava parou | alarme repetido | escrito e dito uma vez, se foi há menos de 1 minuto e não há conversa nem alarme |
| Câmera que nem chegou a abrir | "Parei de ver", com alarme | só na lista de avisos; é dito uma vez se uma rotina a cita pelo nome |
| Painel aberto em várias janelas | todas falavam | fala só a última em que a pessoa clicou; atender em uma encerra o alarme nas outras |

O alarme insistente continua para o que a rotina vigia, como alguém sair. O celular ainda recebe o aviso de câmera que parou.
🟢 `test_camera_that_never_opened_is_not_shouted`, `check_panel.py`. 🟡 A escolha de uma só janela não tem teste automático.

## 27/12/2026 · 1.2.0 · O que passa depressa e o que é bicho

Origem: pedidos do usuário, como avisar quando um gato passar ou quando um parente sair.

| Decisão | Por quê |
|---|---|
| O servidor compara os quadros e olha assim que algo se mexe, no caso do que passa depressa | Um gato cruza a cena entre duas olhadas de 15 s |
| Nesse caso, a segunda confirmação é feita na mesma foto, pelo modelo da conversa | Na foto seguinte ele já saiu |
| Cena parada depois de um "não" espera até 60 s | Menos imagens enviadas e menor custo |
| Quem lê o pedido diz antes se ele é só presença de pessoa ou uma cena | "Cachorro na cozinha" virava "qualquer pessoa na cozinha" |
| Parente sem rosto cadastrado: a rotina vale para qualquer pessoa, e a resposta diz isso | Não fingir que reconhece |

**Medição** com o Gemini: 38 de 38 conversas; as seis mais difíceis, 30 de 30 em cinco repetições.
🟢 `test_what_passes_quickly_is_caught_at_once`, `test_quiet_scene_waits`. 🔴 Falta ver com bichos e câmeras reais.

## 27/12/2026 · A ação é conferida pelo resultado

Origem: uso real. A rotina "a pessoa **tira** os óculos" olhou a cada 5 segundos e nunca avisou. O Domus vê uma foto parada por vez: o modelo descrevia
"homem sem óculos" e respondia "não", porque não via o movimento. Na conversa, ele ainda inventava motivos.

| Decisão | Por quê |
|---|---|
| Antes de olhar, a frase vira o que uma foto pode confirmar: "abre a janela" vira "a janela está aberta" | Só melhorar a pergunta ao modelo de visão não resolveu |
| A conversão acontece na hora de olhar, uma vez por frase | Conserta também a rotina já salva e a escrita à mão |
| O leitor de pedidos já grava o estado, e não a ação | A resposta falada mostra o que será procurado |
| "Alguém abre a geladeira" é ver algo, não "alguém apareceu" | Avisaria por qualquer pessoa que passasse |
| A conversa e o cartão da rotina mostram a última olhada: hora, câmera, o que viu e a conclusão | Dá para saber por que não avisou; o modelo é proibido de supor |
| Se só a visão for local, o que ela viu não vai ao Gemini da conversa | Privacidade |

**Medição** com 12 imagens geradas, de pessoas fictícias, e 14 frases, `gemini-3.5-flash-lite`:

| | Deveria avisar | Não deveria |
|---|---|---|
| Antes | 20 de 32 | 38 de 38 |
| Só com a pergunta melhorada | 28 de 32 | 38 de 38 |
| Com a conversão | 48 de 48 | 57 de 57 |

- Sala vazia não conta como "a pessoa está sem…": eram 9 alarmes falsos em 64, com outra câmera vigiando junto; ficaram 0.
- Se o resultado já é verdade ao ligar a rotina, ela avisa logo. 🟡 Um gesto que não deixa resultado, como um aceno rápido, ainda pode passar entre duas olhadas.

🟢 `test_an_action_is_checked_by_its_result`; o caso completo, com imagens geradas e o Gemini real, avisou na segunda olhada. 🔴 Falta confirmar com a câmera do usuário.

## 26/12/2026 · Autônoma, com contexto e lista na conversa

Origem: o usuário pediu para ela criar rotinas sozinha, entender a conversa inteira e mostrar a lista. No histórico, uma rotina
pedida nunca foi salva: ele disse só "Domus", o rascunho sumiu, e o modelo depois afirmou "ajustado para 10 segundos".

| Decisão | Por quê |
|---|---|
| **Muda** o "sim" antes de vigiar: pedido direto cria na hora e a resposta diz o que ligou e para onde vão as imagens | O pedido já é a ordem; a pergunta fica só para quem pensou alto |
| O leitor recebe as 5 últimas falas, as rotinas, a última tratada e o rascunho | Antes via uma frase solta |
| Intenção `talk`: dúvida sobre a rotina vai ao modelo da conversa, com o estado verdadeiro | "15 segundos não é muito?" precisa de resposta, não de edição |
| Por 4 falas depois de tratar de rotinas, toda fala passa pelo leitor | "Ajustar para 10 segundos" não tem palavra que lembre rotina. Custa cerca de 1 segundo |
| Saíram do prompt os exemplos do caso do usuário | Exemplo igual ao pedido esconde se ela entende |
| Intervalo entre olhadas por rotina (`every`, 5 a 3600 segundos) | Pedido dele |
| Rosto desconhecido não trava: vale para qualquer pessoa e ela diz isso | Menos perguntas; se há outros rostos cadastrados, ainda pergunta quem é |
| Pedir de novo a mesma rotina atualiza a que existe | Não duplicar |
| "Quem" é ignorado se a cena não descreve uma pessoa | "Tem caixa na porta" virava aviso sobre quem pediu |

**Medições:** `routines_real.py`, com pedidos fora do prompt e a conversa que falhou: 60 de 60. As primeiras rodadas deram 28 de 30, e delas saíram
a ordem de criação, a regra do "quem" e a resposta no idioma da fala.

## 26/12/2026 · Rotina que vê algo na imagem

Origem: o usuário pediu "se você me ver sem óculos, me avise" e o Domus só sabia horário, sair e aparecer.

| Decisão | Por quê |
|---|---|
| Terceiro evento, `sees`, com a frase do que ver (`what`), respondida com sim, não ou em dúvida | Vale para qualquer coisa, sem treinar um detector para cada uma |
| Quem julga é o modelo de visão escolhido, a cada 15 segundos (`CHECK`) | Uma consulta por imagem custaria sete vezes mais |
| Duas respostas "sim" seguidas, a segunda 4 segundos depois | Uma só pode ser engano |
| Avisa uma vez e só repete depois de deixar de ser verdade | "Toda vez" não é a cada 15 segundos |
| Se é sobre alguém cadastrado, só olha quando reconhece o rosto; com mais gente, manda só o recorte da pessoa | Não julgar outra pessoa e mandar menos imagem |
| Com o Gemini, a imagem sai do computador, e o pedido de "sim" diz isso | É a única rotina que faz isso |
| "Me avisa" aqui é uma frase; "me chama" ou perigo é o alarme insistente | Tocar por 5 minutos por causa dos óculos seria demais |

**Medições:** `routines_real.py` 14 de 14 conversas; `scene_real.py` 12 de 12 fotos públicas, com e sem óculos.
🟡 Fotos de retrato são mais fáceis que uma sala. Lente sem aro, reflexo ou rosto longe podem enganar ou dar "em dúvida".

## 26/12/2026 · Rotinas por voz, várias câmeras e vários microfones

Origem: pedido do usuário. "Fica de olho na câmera e, se um idoso ou meu pai sair, me chame", tudo falando e editável.

| Decisão | Por quê |
|---|---|
| O modelo só transforma a fala em uma rotina de formato fixo; quem vigia e executa é o servidor | Não depende do modelo nem gasta chamadas enquanto vigia |
| Detector YOLOX-S no processador, Apache-2.0 | Sem custo por imagem, e a placa fica livre |
| Rosto dá o nome, corpo mantém o acompanhamento | A pessoa vira de costas |
| 20 segundos sem ver antes de avisar, ajustável de 5 a 600 | Evita alarme por um passo fora do quadro |
| Câmera USB pelo navegador, com relógio em `Worker` | O WSL não acessa a webcam, e a aba escondida atrasa os relógios |
| Celular pelo Home Assistant | Já é a ponte da casa; não cria outra conta |
| Todos os campos do formato são obrigatórios | Com `start` e `end` opcionais, "entre dez da noite e seis da manhã" sumia em 4 de 6 tentativas; depois, 24 de 24 certas |
| O modelo não diz que apagou ou mudou rotina | Disse "Rotina apagada" sem apagar |
| O formato não usa opção vazia | O Gemini respondia erro 400 e só o teste com o modelo real mostrou |

**Medições:** pessoas achadas em 240 de 240 cenas montadas com fotos públicas, nenhuma em 20 imagens de ruído, cerca de 100 ms por imagem.
Conversas com o Gemini real e casa simulada: 10 de 10. Leitura do pedido em cerca de 1 segundo.
🟡 Cenas montadas são mais fáceis que uma sala real, escura ou com móveis na frente.

**Microfones:** ver [../studio/conversa.md](../studio/conversa.md). **Yoosee:** ver [../studio/cameras.md](../studio/cameras.md).
