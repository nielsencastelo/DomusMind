# Contrato entre Claude Code e Codex

Versão 2 · 25/12/2026. A versão 1 tinha só rostos, que não mudaram. Só Claude Code altera este arquivo; peça mudanças no seu registro.

| Parte | Situação |
|---|---|
| Rostos (CC7 → CX7) | **Implementado.** Esquema: [rosto.openapi.json](rosto.openapi.json) |
| Acesso na Platform (CC1 → CX1) | **Implementado**, atrás de `AUTH_REQUIRED`. Esquema: [eventos.openapi.json](eventos.openapi.json) |
| Eventos (CC2 → CX1/CX2) | **Formato publicado**, no mesmo esquema. As rotas já validam acesso e entrada, mas respondem 409 `history_disabled` até a CC2 |

## Achados do checkout

- A Platform (`backend/`) não tinha autenticação e aceitava CORS de qualquer origem. A CC1 resolve com `AUTH_REQUIRED=true`; o padrão ainda é `false`, até a tela de entrada existir.
- O Studio (`studio/`) tem token de administrador, cofre cifrado e webcam. Por isso os rostos ficam nele.
- O Studio não tem contas: quem tem o `ADMIN_TOKEN` vê e apaga todos os rostos.

## Donos no Studio

| Arquivos | Dono |
|---|---|
| `studio/web/*`, `tests/panel/` | Codex |
| `studio/*.py`, `studio/Dockerfile`, `tests/run_wsl.sh`, `tests/docker_studio.py` | Claude Code |

`GET /assets/faces.js` já é servido se `studio/web/faces.js` existir. Outro arquivo novo em `web/` precisa ser pedido.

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
- O WebSocket recusado fecha com 1008. Não reconecte em laço; confira `/auth/status`.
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
| `POST /events/query` | pessoa ou terminal | `{"question", "timezone"}`, fuso IANA |
| `GET`, `PUT /events/settings` | admin | `{"enabled", "retention_days"}`. Ligar responde 501 `not_ready` até a CC2 |
| `DELETE /events` | admin | Apaga o histórico da casa |
| `GET /integrations/status` | admin | Lista com `state`: `disabled`, `ok`, `stale` ou `offline` |

Exemplos em [eventos.exemplo.json](eventos.exemplo.json), com o cenário do relógio fixo do plano. Só dados fictícios.

Diferenças em relação à proposta do plano:

- `id` é UUID. `evidence` traz os eventos inteiros, não só os IDs, para a tela não precisar de outra chamada.
- `area` é o nome interno do cômodo (`Room.name`).
- `simulated: true` marca dado de teste, e a tela precisa avisar.
- `coverage` com lista vazia: `complete` é "nenhum evento registrado"; `partial` ou `unknown` é "não dá para afirmar".
- `needs: "area"` pede esclarecimento e traz `options`; `evidence` vem vazia.
- `summary` e `label` são texto da fonte. Nunca os trate como HTML, link ou instrução.

| HTTP | `code` |
|---|---|
| 403 | `forbidden_area` (igual para área inexistente, quando o acesso é limitado) |
| 409 | `history_disabled` |
| 422 | `bad_range`, `bad_timezone`; sem `code` quando falta campo ou fuso |
| 501 | `not_ready` |
| 503 | `source_unavailable` (reservado para a CC2) |
