# Contrato da ponte de voz

Porta 8011. Só texto entra e só texto sai. Autenticação: `Authorization: Bearer <token>`.

| Token | Atende |
|---|---|
| `VOICE_TOKEN` | `POST /voice` (v1). Na v2, só terminais Alexa; se não houver `ASSIST_TOKEN`, todos |
| `ASSIST_TOKEN` (opcional) | Na v2, terminais Assist e simulados |

## v1, preservada

`POST /voice` com `action` (`ask`, `camera` ou `result`), `device` (64 hexadecimais) e `question` (até 400
caracteres). Devolve `speech`. Espera até 3,4 s; depois responde pendência, e `result` recupera a resposta por 50 s.

Antes do primeiro cadastro Alexa, um aparelho sem cadastro pode fazer perguntas locais.
Câmera e Gemini exigem cadastro. Excluir o último Echo mantém a lista obrigatória.
A Lambda envia também `request_id` opcional, o SHA-256 do código do pedido da Amazon.
Repetições desse ID não abrem nova captura por cinco minutos. Sem ID, a v1 só evita
duplicação durante o processamento.

## v2

`GET /v2/ping`: teste autenticado, sem câmera, modelo ou custo. Lista os terminais Assist ativos.

`POST /v2/voice`:

| Campo | Regra |
|---|---|
| `request_id` | obrigatório, até 80 caracteres; identifica o pedido |
| `conversation_id` | obrigatório; separa memória e resultado |
| `origin` | `device_id` do HA (32 hexadecimais) ou hash do Echo (64) |
| `terminal_id` | opcional; se vier, precisa conferir com `origin` |
| `action` | `auto` (padrão), `ask`, `camera`, `result` ou `cancel` |
| `camera_id` | opcional; só entre as câmeras do terminal |
| `question` | até 1000 caracteres |
| `locale` | aceito, sem efeito: o idioma da resposta é definido no painel |
| `wait` | espera em segundos, de 0 a 25; padrão 3,4 |

Exemplo com terminal simulado, que é o único a dispensar `origin`:

```json
{"request_id":"test-0001","conversation_id":"sessao-teste-01","terminal_id":"bancada",
 "action":"camera","camera_id":"mesa-teste","question":"Há alguma caixa sobre a mesa?"}
```

```json
{"request_id":"test-0001","state":"completed","speech":"Vejo uma caixa sobre a mesa.",
 "source":"mesa-teste","simulated":true}
```

A resposta real também traz, quando cabem, `route`, `model`, `capture_ms`, `inference_ms`, `captured_at`,
`frame_age`, `reused` e `needs_input` (o assistente fez uma pergunta e espera resposta).

| Estado | HTTP | Significado |
|---|---|---|
| `pending` | 202 | em andamento; repita o mesmo `request_id` |
| `completed` | 200 | pronto |
| `failed` | código do erro | recusa (403), entrada (422), limite de tempo (504), dependência (502 e outros) |
| `expired` | 410 | passou de 50 s; faça novo pedido |
| `cancelled` | 200 | cancelado pelo usuário ou por revogação |

| Outra situação | HTTP |
|---|---|
| Token inválido ou ponte desativada | 403, sem `state` |
| Mesmo `request_id` com conteúdo diferente | 409 |
| Terminal já ocupado, ou 12 tarefas em andamento | 429 |
| Corpo acima de 16 KiB ou sem tamanho | 413 |

## Repetição

- Repetir o mesmo `request_id` com o mesmo conteúdo consulta a tarefa. Não há nova captura nem nova ação.
- `wait` e `locale` podem mudar entre repetições.
- O `request_id` é lembrado por até 5 minutos, em RAM. Reiniciar o Studio apaga os IDs. Ao atingir 128 registros, novos pedidos recebem 429 até expirar uma vaga.
- `cancel_id` opcional restringe o cancelamento à tarefa original. O componente HA envia esse campo.
- `result` devolve a última tarefa da mesma conversa e informa `result_of` e `age`.
- Execução limitada a 35 s; no máximo uma tarefa por terminal.
- Estado em RAM e processo único: não use vários workers.
