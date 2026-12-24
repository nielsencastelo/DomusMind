# Reúso do Echo Dot Assist

| Item | Valor |
|---|---|
| Projeto | [Gamer92000/echo-dot-assist](https://github.com/Gamer92000/echo-dot-assist) |
| Revisão lida | `b4016c4371298fbbaeee1867ddc8322161757c41`, de 24/12/2026. É a mesma indicada no pedido |
| Licença | MIT, Copyright (c) 2026 Julian Imhof |
| Integridade | SHA-256 de cada arquivo em [upstream.lock.json](../../integrations/echo_dot_assist/upstream.lock.json) |

Na revisão independente, os 14 hashes foram reconferidos por HTTPS na mesma revisão.

Leitura por `git show`, sem checkout. Nada do projeto foi executado ou compilado.

## Classificação

| Material | Classe | Uso na 1.1 |
|---|---|---|
| `tests/fake_ha_remote_followup.py`, `tests/fake_ha_remote_retry.py` | adaptado | [followup.py](../../tests/compat/echo_dot_assist/followup.py): regras de continuação e de espera após falha |
| `LICENSE` | incorporado | cópia em `tests/compat/echo_dot_assist/LICENSE.echo-dot-assist` |
| Satélite pelo protocolo ESPHome | interoperável por contrato | o Home Assistant fala com o satélite; o DomusMind fala com o Home Assistant. **Sem teste físico** |
| Satélite por Wyoming | interoperável por contrato, alternativa | mesmo caminho pelo Home Assistant. **Sem teste** |
| `NOTICE`, `README.md`, `DEVELOPMENT.md`, `devices/brownie/README.md`, wiki (In Home Assistant, Advanced) | apenas estudado | requisitos e limites abaixo |
| `proto_esphome.c`, `esphome_api.h`, `proto_wyoming.c`, `wyoming.c`, `wyoming.h`, `esphome_common.py`, `fake_ha_esphome.py` | apenas estudado | mapa de eventos abaixo |

Lidos por inteiro: `LICENSE`, `NOTICE`, `esphome_common.py`, os dois testes adaptados, `esphome_api.h`,
`wyoming.h`, `proto_wyoming.c` e `wyoming.c`. Os demais foram lidos em parte.

**O que mudou na adaptação.** No original, o teste faz o papel do Home Assistant contra o programa em C. Aqui o
Home Assistant é real e o objeto adaptado faz o papel do terminal. Não há áudio, protocolo ESPHome nem Echo.

Não foram importados código em C, binários, firmware, instaladores ou atualizadores. Por isso as dependências de
terceiros citadas no `NOTICE` não acompanham este pacote.

## Fatos usados na integração

| Tema | ESPHome (padrão) | Wyoming |
|---|---|---|
| Continuação | `continue_conversation` igual a `"1"` no fim da intenção reabre o microfone | não identificada no código lido |
| Texto da resposta | recebido pelo terminal | não recebido; só a transcrição do pedido |
| Cancelamento | o terminal descarta eventos do pedido cancelado | sem cancelamento no protocolo do satélite, segundo comentário do código |
| Criptografia | chave gerada pelo Home Assistant | sem chave |
| Escolha | recomendada | quando o ESPHome não for viável |

- A wiki recomenda Home Assistant 2026.8 ou posterior.
- O satélite aparece como dispositivo ESPHome, com seleção própria do pipeline do Assist.
- O registro do Home Assistant fornece o `device_id`. É ele que identifica o terminal no Studio.

## Limites

- Echo Dot 4 (`brownie`, B7W64E): o projeto relata conexão de uma unidade ao Home Assistant, com voz ainda não testada.
- O satélite substitui a Alexa naquele aparelho. As funções da Amazon não continuam automaticamente.
- Nenhum terminal físico foi usado aqui. O teste adaptado não prova que um Echo funciona.
