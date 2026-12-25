# Alexa: configurar e usar

Guia para quem vai usar o Domus em um Echo comum. O Echo não é modificado, e suas luzes e rotinas continuam iguais. O painel
tem um resumo deste guia na tela **Ajuda**, que também mostra quais etapas já estão prontas.

**Situação em 24/12/2026:** testado com uma Alexa simulada. Ainda não foi testado com a Amazon e um Echo reais.

## Como funciona

Você fala com o Echo → a Amazon envia o texto ao **seu site** → o computador de casa busca a pergunta, consulta a IA e responde →
o Echo fala a resposta.

| Peça | O que é | Custo |
|---|---|---|
| Skill "Central Domus" | aplicativo de voz, em modo de teste, só na sua conta | grátis |
| Site da ponte | sistema Django na sua hospedagem | incluído, se o plano aceitar Python |
| Agente | roda no Docker, ao lado do Studio | grátis |

O computador, o Docker e o Ollama precisam estar ligados para o Domus responder.

# Parte 1 · Configurar, uma única vez

Tenha em mãos: a conta Amazon **do Echo**, acesso ao painel, FTP e SSH da hospedagem, e o Studio já respondendo no painel.

## 1. Preparar o Studio

1. Abra <http://localhost:8787>. Se aparecer o aviso de modelo, escolha um e clique em **Usar este modelo**.
2. Em **Assistente**, marque **Ativar a ponte de voz**. Para usar câmera, marque também **Permitir consulta à câmera por voz**.
   Salve.

✅ *Confira:* em **Ajuda → Verificar etapas**, as duas primeiras linhas ficam com ✓.

## 2. Criar a skill

1. Entre em <https://developer.amazon.com/alexa/console/ask> com a conta do Echo e clique em **Create Skill**.
2. Nome: `Central Domus`. Idioma principal: **Portuguese (BR)**.
3. Tipo **Custom** e hospedagem **Provision your own**. Modelo inicial: **Start from Scratch**.
4. Abra **Interaction Model → JSON Editor**. No painel do Domus, em **Ajuda**, clique em **Copiar modelo da skill** e cole ali,
   no lugar de tudo.
5. Salve e clique em **Build**. Espere o aviso de sucesso.
6. Copie o **Skill ID**: começa com `amzn1.ask.skill.` e aparece em **Endpoint**.

Os nomes dos botões podem mudar um pouco, pois são da Amazon.

✅ *Confira:* o Build termina sem erro.

## 3. Publicar o site

**Na VPS**, siga [Ponte em Docker](../kinghost/docker.md#na-vps) e, no resto deste guia, troque `https://nazaap.com/domus` pelo
endereço dela.

**Na KingHost**, siga os **passos 2 a 5** de [Publicar na KingHost](../kinghost/README.md#2-criar-a-aplicação-na-kinghost). Você vai precisar do
Skill ID. No fim, guarde a linha `RELAY_TOKEN=...`, que é uma senha.

✅ *Confira:* `https://nazaap.com/domus/` mostra "Domus no ar.".

## 4. Ligar o computador de casa

1. Em `studio/.env`, acrescente:

   ```env
   RELAY_URL=https://nazaap.com/domus
   RELAY_TOKEN=valor_gerado_no_site
   ```

2. Execute `./INICIAR.ps1` no Windows, ou `bash iniciar.sh` no WSL. Com `RELAY_URL` preenchido, ele liga também o agente.

✅ *Confira:* em **Ajuda → Verificar etapas**, "Agente conectado ao site" fica com ✓.

## 5. Ligar a skill ao site

1. No console da Alexa, em **Endpoint**, escolha **HTTPS**.
2. Em **Default Region**, informe `https://nazaap.com/domus/alexa/`. **A barra no final é obrigatória.**
3. No certificado, escolha a opção de autoridade confiável ("My development endpoint has a certificate from a trusted certificate
   authority"). Salve.
4. Em **Test**, troque **Off** por **Development**. Não publique na loja.

## 6. Autorizar o Echo

1. Diga **"Alexa, abrir Central Domus"**. A resposta esperada é "Este aparelho ainda não foi autorizado".
2. No servidor, por SSH, veja o código do aparelho e autorize:

   ```bash
   cd /home/nazaap/apps_wsgi && source env_domus/bin/activate && cd domus
   python manage.py aparelhos
   python manage.py aparelhos --autorizar CODIGO_DE_64_CARACTERES
   ```

3. No painel, em **Terminais**, cadastre o mesmo código com o tipo **Echo original (skill)**. Marque **Perguntas gerais**. Se a IA for o
   Gemini, marque **Permitir que este terminal use o Gemini**. Se quiser, marque também **Consultar câmera** e a câmera permitida.

✅ *Confira:* "Alexa, abrir Central Domus" responde "Domus pronto". Depois da primeira pergunta, todas as etapas em **Ajuda** ficam
com ✓.

Para outro Echo da mesma conta, repita só a etapa 6.

# Parte 2 · Usar no dia a dia

Comece sempre com **"Alexa, abrir Central Domus"** e espere a resposta.

| Diga | O que acontece |
|---|---|
| "pergunte quanto é sete vezes oito" | responde uma pergunta geral |
| "me explique por que o céu é azul" | o mesmo, com outra frase |
| "verifique a câmera" | tira uma foto nova e descreve |
| "na câmera, há uma pessoa" | responde sobre a foto nova |
| "na câmera do escritório, há uma caixa" | usa a câmera desse cômodo, se ela for permitida |
| "resultado" | repete a última resposta, por até 50 segundos |
| "sair" | volta à Alexa normal |

- **Comece as perguntas gerais com "pergunte" ou "me explique".** Sem isso, a Alexa pode não entender.
- **Demorou?** O Domus diz que está processando. Espere alguns segundos e diga "resultado". É comum na primeira pergunta do dia,
  enquanto o modelo carrega.
- **Luzes e rotinas ficam fora da Central Domus:** "Alexa, acenda a luz do escritório", como sempre.
- **Webcam não funciona por voz.** A EMEET só é usada pelo painel; por voz, use uma câmera cadastrada em **Visão**.

## Bom saber

- Qualquer pessoa perto do Echo pode perguntar, inclusive sobre a câmera. Autorize câmera só onde fizer sentido.
- A pergunta e a resposta, em texto, passam pela Amazon e pelo seu site. As fotos não.
- A IA pode errar. Não use as respostas para segurança, portões ou alarmes.

# Parte 3 · Quando algo não funciona

Comece por **Ajuda → Verificar etapas** e depois **Diagnóstico → Verificar agora**.

| O que você ouve ou vê | O que fazer |
|---|---|
| A Alexa não encontra a Central Domus | skill em **Development**, mesma conta do Echo, idioma português do Brasil e Build feito |
| "Houve um problema com a resposta da skill" | Endpoint com `/alexa/` e a barra final; site no ar; veja o log de erros da hospedagem |
| "Este aparelho ainda não foi autorizado" | etapa 6, item 2 |
| "O Domus não autorizou este pedido" | etapa 6, item 3, e a ponte de voz da etapa 1 |
| "O computador do Domus está desligado ou sem internet" | ligue o computador e o Docker; confira a etapa 4 |
| "Ainda estou processando" várias vezes | modelo grande demais; escolha um menor em **Assistente** |
| Responde sobre a câmera errada | cite o cômodo, e confira o nome dele em **Visão** |
| Diagnóstico: "O site recusou o RELAY_TOKEN" | o valor em `studio/.env` é diferente do que está no `.env` do site |

## Pausar ou remover

- **Pausar:** desmarque **Ativar a ponte de voz**, em **Assistente**.
- **Bloquear um Echo:** revogue-o em **Terminais**.
- **Remover tudo:** veja [Desligar](../kinghost/README.md#desligar). A Alexa continua funcionando normalmente.

A alternativa com AWS Lambda está em [ALEXA.md](../voice-1.1/ALEXA.md).
