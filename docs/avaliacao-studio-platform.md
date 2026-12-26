# Studio e Platform: o que fica, o que vem e o que espera

26/12/2026. Avaliação de uma proposta de auditoria ampla, com 15 documentos e possível nova arquitetura, à luz do uso real: **só o Studio**.

## Conclusão

O **Studio é o produto**. A Platform fica no repositório, opcional e parada. O que ela tem de melhor entra no Studio uma parte por vez, sem os
serviços pesados. Não vale reescrever, criar um "núcleo compartilhado" nem trocar a estrutura de pastas agora.

Hoje a única ligação é por rede e opcional: `server.py` envia texto a `/api/v1/chat` ou `/chat/query` nos modos "DomusMind", e o Diagnóstico
testa `/api/v1/health`.

## Item por item

| Ideia da proposta | Decisão | Por quê |
|---|---|---|
| Uma Domus só, sem escolher backend | ✅ já é assim na conversa | Os modos da Platform continuam só como opção |
| Memória que dura, corrige e esquece | ✅ **feito** | [lembrar/](lembrar/README.md) |
| "O que aconteceu ontem?" com períodos sem cobertura | ✅ **feito** | idem |
| Memória separada por morador | ✅ **feito** na conversa | Por rosto ou voz; não vira permissão |
| Rotinas, várias câmeras, aprovação de ações | ✅ já existia | [rotinas/](rotinas/README.md) |
| Sugerir automações pelo hábito | 🕐 depois | Precisa de semanas de histórico, que começa a ser guardado agora |
| Detectar animais, entregas e veículos | 🕐 depois | O detector de pessoas atual vem de um modelo que conhece outras classes; falta medir |
| Exportar as memórias | 🕐 depois | Útil, simples |
| Dividir `studio/server.py`, com mais de 3 mil linhas | 🕐 próximo passo de organização | Vale, mas em etapa própria e sem mudar comportamento |
| PostgreSQL, Redis, Celery, LangGraph, pgvector no Studio | ❌ não | Nenhuma função atual precisa deles, e tornariam a instalação pesada |
| RAG para tudo | ❌ não | Poucos fatos curtos |
| Next.js no lugar do painel | ❌ não | O painel atual funciona sem etapa de construção |
| Reorganizar tudo em `apps/`, `core/`, `modules/` | ❌ não agora | Quebra Docker, scripts e testes sem ganho para quem usa |
| 15 documentos de auditoria | ❌ não | Esta página basta |

## Depende da sua aprovação

Nada foi removido.

1. **Platform** (`backend/`, `frontend/`, `docker-compose.yml`, `nginx.conf`): manter parada, mover para outro repositório ou remover. Recomendação:
   mover, depois de um mês usando só o Studio.
2. **`notebooks/`**: nove experimentos, que nenhum script de instalação usa. Recomendação: irem junto com a Platform.
3. **Modos "DomusMind"** na lista da Central: esconder quando a Platform não estiver configurada.
