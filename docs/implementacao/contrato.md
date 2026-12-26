# Contrato entre servidor e interface

Versão 6 · 26/12/2026. Acrescenta `/ha` no Studio, descrito em [casa/](../casa/README.md). O restante não mudou.

| Parte | Situação |
|---|---|
| Rostos | Servidor e tela prontos. Esquema: [rosto.openapi.json](rosto.openapi.json) |
| Acesso à Platform | Servidor e tela prontos, atrás de `AUTH_REQUIRED`. Esquema: [eventos.openapi.json](eventos.openapi.json) |
| Eventos | Servidor e tela prontos, desligados até um administrador ligar. Mesmo esquema |
| Memória, sugestões e avisos | Servidor e tela prontos. Mesmo esquema |

## Achados do checkout

- A Platform (`backend/`) não tinha autenticação e aceitava CORS de qualquer origem. `AUTH_REQUIRED=true` resolve; o padrão ainda é `false`, para não deixar de fora quem atualiza sem conta.
- O Studio (`studio/`) tem token de administrador, cofre cifrado e webcam. Por isso os rostos ficam nele.
- O Studio não tem contas: quem tem o `ADMIN_TOKEN` vê e apaga todos os rostos.

## Arquivos do Studio

`GET /assets/faces.js` serve `studio/web/faces.js`. Outro arquivo novo em `web/` precisa entrar na lista de `server.py:asset`.

## Rotas de rostos

Todas no painel (porta 8787), com `Authorization: Bearer <ADMIN_TOKEN>`. Não existem na ponte de voz (8011).

| Rota | Corpo | Resposta |
|---|---|---|
| `GET /faces` | — | Estado |
| `POST /faces/settings` | `{"enabled": true, "cloud_name": false}` | Estado. Envie sempre os dois campos |
| `POST /faces/check` | `{"image": "<JPEG base64>"}` | `{"ok": false, "code": "too_small", "message": "…"}`. Não guarda nada |
| `POST /faces/people` | `{"name": "Ana", "images": [3 a 5], "consent": true}` | Estado. Com `person_id`, refaz as fotos |
| `POST /faces/people/{id}` | `{"name": "Aninha"}` | Estado |
| `DELETE /faces/people/{id}` | — | Estado. Funciona com o recurso desligado |
| `DELETE /faces` | — | Estado. Apaga todos e desliga |
| `POST /faces/identify` | `{"image": "…"}` | `{"faces": [{"person": {"id": "p-…", "name": "Ana"}, "box": [83, 83, 833, 833]}]}` |

Estado:

```json
{"available": true, "broken": false, "enabled": true, "cloud_name": false,
 "min_samples": 3, "max_samples": 5, "max_people": 20,
 "people": [{"id": "p-0123456789ab", "name": "Ana", "samples": 3, "consent_at": 1798221600.0,
             "updated_at": 1798221600.0, "outdated": false}]}
```

- `box` é `[x, y, largura, altura]` em milésimos da imagem **enviada**. Se o vídeo estiver espelhado na tela, espelhe a caixa.
- `person: null` é um rosto visto e não reconhecido. Lista vazia é nenhum rosto.
- Imagem: JPEG, base64 sem `data:`. O corpo inteiro, com todas as fotos, tem limite de 2,3 MB (413). Use até 640 px de largura.

## Erros

`{"detail": "texto em português", "code": "…"}`. Decida pelo `code`; mostre `detail` traduzido por `i18n.js`.

| HTTP | `code` |
|---|---|
| 404 | `not_found` |
| 409 | `disabled`, `store_broken`, `name_taken`, `already_enrolled`, `full` |
| 422 | `no_face`, `many_faces`, `too_small`, `bad_light`, `blurry`, `samples_differ`, `bad_name` |
| 503 | `models_missing` |

Sem `code`: 400 `JPEG inválido.`, 403 token errado, 413 corpo grande e 422 de validação (falta consentimento, menos de 3 fotos).

## Mudança em `POST /ask`

O pedido não muda. A resposta pode ganhar dois campos opcionais:

- `person: {"id", "name"}`: única pessoa na imagem, reconhecida.
- `action: "open_faces"`: a pessoa pediu para cadastrar ou apagar o rosto. Abra a tela de rostos. Nada foi gravado ou apagado.

"Quem sou eu?" e "quem está aí?" têm resposta fixa (`provider: "local"`, `model: "rostos"`), se o recurso estiver ligado.
Sem `image`, a resposta pede para ligar a webcam.

## Rotas de vozes

Só no painel, como as de rostos. O estado, os erros e os códigos são os mesmos; detalhes em [vozes/](../vozes/README.md).

| Rota | Corpo |
|---|---|
| `GET`, `DELETE /speakers` | — |
| `POST /speakers/settings` | `{"enabled", "cloud_name"}` |
| `POST /speakers/check`, `/speakers/identify` | `{"audio": "<WAV base64>"}` |
| `POST /speakers/people` | `{"name", "audios": [3 a 5], "consent": true, "person_id"}` |
| `POST`, `DELETE /speakers/people/{id}` | `{"name"}` para renomear |

- Áudio: WAV de 16 kHz, mono, 16 bits, até uns 15 s. Com cinco gravações, use até 9 s em cada.
- `identify` devolve `{"heard", "person"}`. `heard`: `ok`, `unknown` ou `short` (pouca fala para decidir).
- Códigos próprios, 422: `too_short`, `too_quiet`, `too_loud`, `bad_audio`.
- `POST /listen` pode devolver também `heard` e `person`. Repasse em `POST /ask` como `heard` e `speaker` (o `id`).
- `/ask` pode devolver `action: "open_voices"` e `private: true`. Com `private`, não envie a resposta à voz do Gemini.

## Regras que a interface não pode furar

- `consent: true` só com caixa marcada pela pessoa, nunca já marcada.
- Rosto reconhecido não libera tela, ação nem dado. Escreva "parece ser", não "é".
- Não guarde fotos nem nomes em `localStorage`; descarte as fotos ao concluir, cancelar, trocar de tela ou sair.
- `cloud_name` precisa dizer que o nome reconhecido vai ao Google.

## Acesso na Platform

Base `/api/v1`, porta 8000. Erros no mesmo formato dos rostos: `{"detail", "code"}`.

| Rota | Quem | Observação |
|---|---|---|
| `GET /auth/status` | público | `{"required": true, "user": null}`. Primeira chamada da interface |
| `POST /auth/login` | público | `{"name", "password"}` → pessoa, e cookie `HttpOnly` |
| `POST /auth/logout` | pessoa | Revoga a sessão |
| `GET /auth/me` | pessoa ou terminal | `{"id", "name", "role", "home", "areas"}` |
| `GET /auth/sessions`, `DELETE /auth/sessions/{id}` | pessoa | Só as próprias |
| `GET`, `POST /auth/terminals`, `DELETE /auth/terminals/{id}` | admin | `token` aparece só na criação |

- **A interface não vê nem guarda token.** Use `credentials: "include"` em todo `fetch`. O cookie também vale para `<img>` de vídeo e WebSocket.
- Mostre a entrada se `required && !user`. Com `required: false`, tudo segue como hoje, sem entrada.
- Contas são criadas só no servidor: `python -m app.accounts criar NOME --admin`. Não há cadastro nem recuperação de senha pela tela.
- Papéis: `admin` (tudo), `member` (conversar, ver câmeras, luzes) e `terminal` (consulta e eventos das próprias áreas).
- Para `member`, câmeras chegam com `source_url: ""` e sem usuário e senha. Configuração, memória e modelos respondem 403.
- O WebSocket confere a identidade a cada mensagem e fecha com 1008 se ela não valer mais. Não reconecte em laço; confira `/auth/status`.
- Ao receber 401, limpe todo dado em memória e volte à entrada.

| HTTP | `code` |
|---|---|
| 401 | `unauthenticated`, `bad_credentials` |
| 403 | `forbidden`, `bad_origin` |
| 404 | `not_found` |
| 429 | `too_many_tries`, com `Retry-After` em segundos |
| 503 | `auth_unavailable` |

## Eventos

| Rota | Quem | Observação |
|---|---|---|
| `GET /events?from&to&area&limit&cursor` | pessoa ou terminal | `from` incluído, `to` excluído, ambos com fuso; até 90 dias; `limit` 1 a 100 |
| `POST /events/query` | pessoa ou terminal | `{"question", "timezone", "language"}`: fuso IANA; `pt` (padrão), `en` ou `es` |
| `GET`, `PUT /events/settings` | admin | `{"enabled", "retention_days"}`, de 1 a 90 dias. Sem fonte configurada, ligar responde 409 `no_source` |
| `DELETE /events` | admin | Apaga o histórico da casa. Não apaga nada no Frigate |
| `GET /integrations/status` | admin | Lista com `state`: `disabled`, `ok`, `stale` ou `offline` |

Exemplos em [eventos.exemplo.json](eventos.exemplo.json). Só dados fictícios.

- `id` é UUID. `evidence` traz os eventos inteiros, não só os IDs, para a tela não precisar de outra chamada.
- `area` é o nome interno do cômodo (`Room.name`).
- `simulated: true` marca dado de teste, e a tela precisa avisar.
- `coverage` com lista vazia: `complete` é "nenhum evento registrado"; `partial` ou `unknown` é "não dá para afirmar".
- `needs: "interval"` pede o período, e `interval` vem `null`. Sem período na pergunta, valem as últimas 24 horas.
- `needs: "area"` pede esclarecimento e traz `options`; `evidence` vem vazia.
- `summary` e `label` são texto da fonte. Nunca os trate como HTML, link ou instrução.

| HTTP | `code` |
|---|---|
| 403 | `forbidden_area` (igual para área inexistente, quando o acesso é limitado) |
| 409 | `history_disabled`, `no_source` |
| 422 | `bad_range`, `bad_timezone`, `bad_cursor`; sem `code` quando falta campo ou fuso |
| 503 | `source_unavailable`: fonte fora do ar e nenhum dado do período |

### Conversa

`POST /chat` e o WebSocket respondem perguntas como "O que aconteceu no quintal hoje?" pelo mesmo histórico, sem modelo de linguagem,
com `intent` e `provider_used` iguais a `historico`. Envie `timezone` (IANA) junto de `message`; sem ele, vale `HOME_TIMEZONE`.
A resposta não traz evidências: ofereça o link para a tela de histórico. Ela não é salva na conversa.

## Memória

Só pessoas; terminal recebe 403. Regras em [memoria/](../memoria/README.md).

| Rota | Observação |
|---|---|
| `GET /facts?q` | As próprias e as compartilhadas |
| `POST /facts` | `{"content", "scope", "confirm_shared", "valid_until", "expires_at"}` |
| `PUT /facts/{id}` | O mesmo, com `version` |
| `DELETE /facts/{id}`, `DELETE /facts` | Uma, ou todas as próprias |

- `evidence` é a frase que originou a memória, e só vem para quem a disse. `editable` diz se mostra os botões.
- Códigos: 422 `share_not_confirmed`, `secret`, `empty_fact`, `long_fact`; 409 `stale_version`, `memory_full`; 404; 403.
- Na conversa, os comandos respondem com `intent` igual a `memoria`.

## Sugestões e avisos

Regras em [sugestoes/](../sugestoes/README.md).

| Rota | Quem | Observação |
|---|---|---|
| `GET /proposals`, `POST /proposals/suggest` | admin | `state`: `pending`, `approved`, `rejected`, `expired` |
| `POST /proposals/{id}/simulate` | admin | `{"version"}`. `current: null` quando não foi possível ler |
| `POST /proposals/{id}/decision` | admin | `{"version", "decision": "approve"}` ou `"reject"` |
| `GET /proposals/{id}/export?version` | admin | YAML, só depois de aprovada |
| `GET`, `PUT /alerts/settings` | pessoa | Ligar exige `consent: true` |
| `POST /alerts/preview` | pessoa | Não grava nem envia. `held` diz por que não avisaria |
| `POST /alerts/summary` | pessoa | `{"language"}` → `{"text", "source", "count"}`. `local_ai` pode errar: mostre os avisos junto |
| `GET`, `DELETE /alerts`, `POST /alerts/{id}/seen` | pessoa | Só os próprios |

- `executed` é sempre `false`. Escreva "aprovada", nunca "executada" ou "instalada".
- Códigos: 409 `stale_version`, `already_decided`, `expired`, `blocked`, `not_approved`; 422 `consent_required`.

## Testar sem câmera

No backend, só com `ENV=test`:

- `EVENTS_SYNTHETIC`: caminho de um JSON `{"offline": false, "events": [{"id", "camera", "label", "start", "end", "home"}], "coverage": [{"camera", "start", "end"}]}`.
  Datas ISO com fuso. `camera` precisa ter o nome de uma câmera cadastrada em um cômodo.
- `EVENTS_TEST_NOW`: relógio fixo do histórico, por exemplo `2026-12-25T14:00:00-03:00`.
- Ligue em `PUT /events/settings` com o relógio **antes** dos eventos: nada anterior ao momento de ligar é coletado.
- `python -m app.workers.history_worker` faz uma leitura e termina, sem Celery.
