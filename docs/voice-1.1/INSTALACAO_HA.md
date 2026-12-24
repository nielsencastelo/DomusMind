# DomusMind no Home Assistant

O componente cria um agente de conversa para o Assist. O Home Assistant cuida do áudio; o Studio recebe texto.
Testado com Home Assistant **2026.10.4** em ambiente de teste. Outras versões não foram testadas.

## 1. Preparar o Studio

1. Em **Assistente**, marque "Ativar a ponte de voz" e, se quiser, "Permitir consulta à câmera por voz". Salve.
2. Escolha a credencial em `studio/.env`: `ASSIST_TOKEN`. Instalações vindas da 1.0 não têm esse valor. Use o
   `VOICE_TOKEN` ou acrescente a linha `ASSIST_TOKEN=` com um valor próprio de 32 caracteres ou mais, diferente dos outros, e
   recrie o contêiner com `docker compose up -d --force-recreate`.

## 2. Rede

| Onde está o Home Assistant | Endereço da ponte |
|---|---|
| Contêiner na mesma máquina | `http://studio:8011`, com a rede compartilhada abaixo |
| Outra máquina | rota privada protegida até a porta 8011. O padrão escuta só em `127.0.0.1` |

`localhost` não funciona de dentro de outro contêiner. Descubra a rede do Home Assistant com `docker network ls`.
Na pasta `studio`:

```bash
HA_NETWORK=domusmind_default docker compose -f compose.yaml -f compose.ha.yaml up -d --build
```

```powershell
$env:HA_NETWORK = "domusmind_default"
docker compose -f compose.yaml -f compose.ha.yaml up -d --build
```

Todo contêiner dessa rede passa a alcançar as portas do Studio. Use só uma rede confiável. Para desfazer, suba de
novo apenas com `compose.yaml`.

## 3. Copiar o componente

Na raiz do projeto, com o serviço `homeassistant` do Compose principal em execução:

```bash
docker compose exec homeassistant mkdir -p /config/custom_components
docker compose cp custom_components/domusmind homeassistant:/config/custom_components/
docker compose restart homeassistant
```

Em outra instalação, copie a pasta para `/config/custom_components/domusmind` e reinicie o Home Assistant.

## 4. Configurar

1. **Configurações → Dispositivos e serviços → Adicionar integração → DomusMind**. Informe endereço e credencial. O teste
   não usa câmera nem modelo.
2. **Configurações → Assistentes de voz**: crie ou edite um assistente em português e escolha **DomusMind** como agente de
   conversa.
3. Opcional: ative "Preferir processar comandos localmente" no assistente, **ou** "Tentar antes os comandos nativos" nas
   opções do DomusMind. Uma das duas basta. Nos dois casos, exponha ao Assist somente as entidades desejadas.
4. Para voz local, configure [Whisper e Piper](https://www.home-assistant.io/voice_control/voice_remote_local_assistant/)
   no mesmo assistente.

## 5. Autorizar o terminal

1. Faça uma pergunta pelo satélite. A resposta será que o terminal não está autorizado.
2. No painel, em **Terminais**, a origem recusada aparece para cadastro. Confira se é o seu aparelho, dê nome e cômodo e
   escolha as câmeras e permissões.
3. Repita a pergunta. O vínculo pelo `device_id` já basta. "Associar terminal", nas opções da integração, é opcional e
   acrescenta uma conferência.

O Assist **por texto** não informa dispositivo. Para usá-lo, marque "Aceitar perguntas gerais sem terminal identificado".
Mesmo assim ele não acessa câmera nem dispositivos.

## 6. Conferir

| Frase | Esperado |
|---|---|
| "Quanto é sete vezes oito?" | resposta do modelo |
| "O que você vê no escritório?" | captura da câmera autorizada |
| "E agora?" | nova captura da mesma câmera |
| "Na câmera da garagem, há alguém?", sem câmera lá | aviso de que não há câmera; nenhuma outra é usada |

## Alternativa por YAML

Use [ha-rest.yaml](../../studio/integrations/ha-rest.yaml) e
[ha-automation.yaml](../../studio/integrations/ha-automation.yaml), que chamam a v1. Ela aceita somente o `VOICE_TOKEN`.

1. Una `ha-rest.yaml` ao `configuration.yaml`. Em `secrets.yaml`, defina `domus_header: "Bearer <VOICE_TOKEN>"`.
2. Crie a automação e troque `SUBSTITUA_PELO_DEVICE_ID` pelos `device_id` cadastrados em **Terminais**.

Com o YAML e o componente ativos, as frases da automação são atendidas só por ela. Prefira manter um dos dois.

## Diagnóstico

| Sintoma | O que verificar |
|---|---|
| "O Studio não respondeu" | endereço, rede compartilhada e, no Windows, se o contêiner do Studio está ativo |
| "Credencial recusada ou ponte de voz desativada" | token e a opção "Ativar a ponte de voz" |
| "Este terminal ainda não foi autorizado" | cadastro em **Terminais** e associação nas opções |
| "Esta credencial não atende esse terminal" | use `ASSIST_TOKEN` no Home Assistant |
| Pede nova credencial | o Studio recusou o token salvo; informe o atual |
| Pergunta por texto recusada | opção de perguntas sem terminal identificado |

O painel tem a tela **Diagnóstico**, com relatório sem nomes, endereços ou perguntas. "Conectado" quer dizer que houve
pedido válido nos últimos 10 minutos, não que o áudio foi ouvido.

## Remover

1. Escolha outro agente no assistente de voz.
2. Remova a integração DomusMind em **Dispositivos e serviços**.
3. Apague somente a pasta `/config/custom_components/domusmind` e reinicie o Home Assistant.
4. No painel, revogue os terminais.
