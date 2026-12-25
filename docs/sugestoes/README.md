# Sugestões de automação e avisos

O DomusMind propõe uma automação e avisa sobre a casa. **Não aciona nada por conta própria**: aprovar só libera um arquivo para revisar.

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Por que é assim, limites e pendências |
| [../implementacao/contrato.md](../implementacao/contrato.md) | Rotas e erros |

| Código, em `backend/app/` | Papel |
|---|---|
| `services/proposals.py`, `api/v1/proposals.py` | Regra, política, estados, simulação e exportação |
| `services/ha_reader.py` | Leitura do Home Assistant: só `GET`, só na rede local |
| `services/alerts.py`, `api/v1/alerts.py` | Preferências, condições e avisos |
| `workers/home_worker.py` | Confere a cada 60 s e limpa a cada hora |
| `alembic/versions/007_proposals.py` | Tabelas de sugestões, avisos e observações |

**Situação (25/12/2026):** pronto no servidor e na tela **Sugestões e avisos**. 🔴 Não testado com um Home Assistant real.

## Ligar

1. Crie uma conta de administrador: [acesso](../acesso/README.md).
2. No `.env`: `HASS_URL` e `HASS_TOKEN`. Sem eles as sugestões funcionam, mas a simulação não mostra o estado atual e o aviso de luz não sai.
3. Em Cômodos, cadastre as luzes. Só aparelhos cadastrados entram em uma sugestão.
4. `docker compose up -d backend celery_worker celery_beat`.

## Sugestões (administrador)

1. **Procurar sugestões.** Há duas regras: apagar a iluminação externa ao amanhecer e acendê-la ao anoitecer.
2. **Simular.** Mostra o estado lido agora e como ficaria.
3. **Aprovar** ou **rejeitar.** Vale por 30 dias. Se o cadastro mudar, a sugestão ganha outra versão e volta a pendente.
4. **Exportar.** Copie, revise e cole no Home Assistant. A automação nasce desligada.

## Avisos (cada pessoa)

Desligados até a pessoa marcar que aceita. Aparecem só no painel; nada é enviado para fora.

| Aviso | Quando |
|---|---|
| Luz ligada | Pelo menos o número de horas escolhido, visto em leituras seguidas |
| Pessoa registrada | O [histórico](../eventos/README.md) registrou uma pessoa. Não diz quem é |

Há janela de silêncio, máximo por dia e nenhum aviso repetido da mesma situação. **Ver prévia** não grava nem envia.
**Resumir os não lidos** usa só um modelo local (`OLLAMA_BASE_URL` e `LOCAL_MODEL`). Sem ele, mostra uma contagem.

## Desligar

- Avisos: desmarque "Receber avisos". Quando ninguém recebe, a casa não é lida e as observações são apagadas.
- Leitura do Home Assistant: esvazie `HASS_TOKEN`. Isso também desliga o controle de luzes da Platform.
- Só o worker: `docker compose stop celery_beat celery_worker`. Para também a coleta do histórico.
- Remover as tabelas, com o conteúdo: `alembic downgrade 006`.
