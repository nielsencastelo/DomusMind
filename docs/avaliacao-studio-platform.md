# Studio e Platform: o que fica, o que vem e o que espera

26/12/2026. Avaliação de uma proposta de auditoria ampla, com 15 documentos e possível nova arquitetura, à luz do uso real: **só o Studio**.

## Conclusão

O **Studio é o produto**. Em 26/12/2026 o dono aprovou remover a Platform (`backend/`, `frontend/`, `docker-compose.yml`, `nginx.conf`) e os
`notebooks/`. A última versão com eles é a tag `platform-2.0.5`: `git checkout platform-2.0.5 -- backend` traz uma pasta de volta.

Os modos "DomusMind" saíram da tela. A rota `core` de `/ask` e `/status/domus` continuam no servidor, sem uso, porque `test_studio.py` as protege.

## Item por item

| Ideia da proposta | Decisão | Por quê |
|---|---|---|
| Uma Domus só, sem escolher backend | ✅ já é assim na conversa | |
| Memória que dura, aprende, corrige e esquece | ✅ **feito** | [lembrar/](lembrar/README.md) |
| "O que aconteceu ontem?" com períodos sem cobertura | ✅ **feito** | idem |
| Memória separada por morador | ✅ **feito** na conversa | Por rosto ou voz; não vira permissão |
| Rotinas, várias câmeras, aprovação de ações | ✅ já existia | [rotinas/](rotinas/README.md) |
| Sugerir automações pelo hábito | 🕐 depois | Precisa de semanas de histórico, que começa a ser guardado agora |
| Detectar animais, entregas e veículos | 🕐 depois | O detector de pessoas atual vem de um modelo que conhece outras classes; falta medir |
| Exportar | ✅ histórico em planilha; o resto por `pg_dump` | [lembrar/](lembrar/README.md) |
| Dividir `studio/server.py`, com mais de 3 mil linhas | 🕐 próximo passo de organização | Vale, mas em etapa própria e sem mudar comportamento |
| PostgreSQL com pgvector | ✅ **feito**, depois, a pedido do dono | Memória longa, busca por sentido e histórico para auditoria |
| Redis, Celery, LangGraph | ❌ não | Nenhuma função atual precisa deles |
| RAG para tudo | ❌ não | Poucos fatos curtos |
| Next.js no lugar do painel | ❌ não | O painel atual funciona sem etapa de construção |
| Reorganizar tudo em `apps/`, `core/`, `modules/` | ❌ não agora | Quebra Docker, scripts e testes sem ganho para quem usa |
| 15 documentos de auditoria | ❌ não | Esta página basta |
