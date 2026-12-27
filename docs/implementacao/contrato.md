# Contrato entre servidor e interface

Versão 6 · 26/12/2026. Acrescenta `/ha` no Studio, descrito em [casa/](../casa/README.md). O restante não mudou.

| Parte | Situação |
|---|---|
| Rostos | Servidor e tela prontos. Esquema: [rosto.openapi.json](rosto.openapi.json) |
| Memória e histórico | Rotas `/memory` do Studio. Veja [lembrar/](../lembrar/README.md) |

## Achados do checkout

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

Campos das câmeras:

- `view` no pedido: id da câmera de rede de onde veio `image`.
- `patient: true` no pedido: se a busca demorar, a resposta vem logo, com `later: "<chave>"` e o aviso em `answer`. O resto sai em `GET /ask/{chave}`, uma vez só.
- `shots` na resposta: as imagens consultadas, com o nome da câmera. Não as guarde.

## Rotas de vozes

Só no painel, como as de rostos. O estado, os erros e os códigos são os mesmos; detalhes em [vozes/](../vozes/README.md).

| Rota | Corpo |
|---|---|
| `GET`, `DELETE /speakers` | — |
| `POST /speakers/settings` | `{"enabled", "cloud_name"}` |
| `GET`, `POST /speakers/guard` | `{"enabled"}`: obedecer só às vozes cadastradas |
| `POST /speakers/check`, `/speakers/identify` | `{"audio": "<WAV base64>"}` |
| `POST /speakers/people` | `{"name", "audios": [3 a 5], "consent": true, "person_id"}` |
| `POST`, `DELETE /speakers/people/{id}` | `{"name"}` para renomear |

- Áudio: WAV de 16 kHz, mono, 16 bits, até uns 15 s. Com cinco gravações, use até 9 s em cada.
- `identify` devolve `{"heard", "person"}`. `heard`: `ok`, `unknown` ou `short` (pouca fala para decidir).
- Códigos próprios, 422: `too_short`, `too_quiet`, `too_loud`, `bad_audio`.
- `POST /listen` pode devolver também `heard`, `person` e `trust`. Repasse em `POST /ask` como `heard`, `speaker` (o `id`) e `trust`; sem `trust`, com a trava ligada, a fala é tratada como de um estranho.
- `/ask` pode devolver `action: "open_voices"` e `private: true`. Com `private`, não envie a resposta à voz do Gemini.

## Regras que a interface não pode furar

- `consent: true` só com caixa marcada pela pessoa, nunca já marcada.
- Rosto reconhecido não libera tela, ação nem dado. Escreva "parece ser", não "é".
- Não guarde fotos nem nomes em `localStorage`; descarte as fotos ao concluir, cancelar, trocar de tela ou sair.
- `cloud_name` precisa dizer que o nome reconhecido vai ao Google.
