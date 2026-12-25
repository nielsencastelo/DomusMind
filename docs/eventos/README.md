# Histórico de eventos

Guarda o que as câmeras detectaram, para responder "O que aconteceu no quintal nas últimas duas horas?". Lê do
[Frigate](https://docs.frigate.video/); o DomusMind não analisa vídeo por conta própria.

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Por que é assim, limites e pendências |
| [../implementacao/contrato.md](../implementacao/contrato.md) | Rotas, erros e como testar sem câmera |

| Código, em `backend/app/` | Papel |
|---|---|
| `services/event_sources.py` | Leitura do Frigate e fonte sintética dos testes |
| `services/history.py` | Coleta, cobertura, retenção e a consulta única |
| `services/history_query.py` | Entende a pergunta e escreve a resposta, em português, inglês e espanhol |
| `workers/history_worker.py` | Leitura a cada 30 s e limpeza a cada hora |
| `api/v1/events.py`, `api/v1/chat.py` | Rotas e conversa |

**Situação (25/12/2026):** servidor pronto, desligado por padrão. 🔴 Não testado com um Frigate real.

## Ligar

1. Crie uma conta de administrador: [acesso](../acesso/README.md).
2. No `.env`: `FRIGATE_URL=http://IP-DO-FRIGATE:5000` e `HOME_TIMEZONE`. O endereço precisa ser da rede local. A porta 5000 do Frigate não
   pede senha: não a exponha fora de casa.
3. Em Cômodos, cadastre cada câmera com **o mesmo nome que ela tem no Frigate**. É assim que o evento ganha uma área. Câmera sem cadastro é ignorada.
4. `docker compose up -d backend celery_worker celery_beat`.
5. Ligue o histórico na tela, ou em `PUT /api/v1/events/settings`, e escolha a retenção.

## O que é guardado

Tipo do objeto, câmera, área e horários, por 7 dias se você não mudar. **Não** são guardados imagem, áudio, endereço de câmera, nome de pessoa
reconhecida, placa nem descrição.

A retenção daqui é separada. O Frigate guarda vídeos e fotos conforme a configuração dele, e apagar aqui não apaga lá.

## Desligar e apagar

- Desligar para a coleta e bloqueia a consulta. O que já existe vence no prazo.
- Apagar remove tudo do DomusMind, e o que ainda está no Frigate não volta.
- Para remover as tabelas: `alembic downgrade 004`.
