# Studio and Platform: What Stays, What Comes, and What Waits

December 26, 2026. Evaluation of a broad audit proposal, comprising 15 documents and a possible new architecture, in light of actual use: **only Studio**.

## Conclusion

**Studio is the product**. On December 26, 2026, the owner approved removing the Platform (`backend/`, `frontend/`, `docker-compose.yml`, `nginx.conf`) and `notebooks/`. The last version including them is tag `platform-2.0.5`: `git checkout platform-2.0.5 -- backend` brings a folder back.

The "DomusMind" modes have been removed from the screen. The `core` route of `/ask` and `/status/domus` remain on the server, unused, because `test_studio.py` protects them.

## Item by item

| Proposal idea | Decision | Reason |
|---|---|---|
| A single Domus, no backend selection | ✅ already the case in conversation | |
| Memory that lasts, learns, corrects, and forgets | ✅ **done** | [lembrar/](lembrar/README.md) |
| "What happened yesterday?" including periods without coverage | ✅ **done** | Same as above |
| Separate memory for each resident | ✅ **done** in conversation | By face or voice; it does not become a permission |
| Routines, multiple cameras, action approvals | ✅ already existed | [rotinas/](rotinas/README.md) |
| Suggest automations based on habits | 🕐 later | Requires weeks of history, which is only now starting to be stored |
| Detect animals, deliveries, and vehicles | 🕐 later | The current person detector comes from a model that knows other classes; it still needs to be measured |
| Export | ✅ history as a spreadsheet; the rest via `pg_dump` | [lembrar/](lembrar/README.md) |
| Split `studio/server.py`, which has over 3,000 lines | 🕐 next organization step | Worth doing, but as a separate step and without changing behavior |
| PostgreSQL with pgvector | ✅ **done** later, at the owner's request | Long-term memory, search by meaning, and history for auditing |
| Redis, Celery, LangGraph | ❌ no | No current feature needs them |
| RAG for everything | ❌ no | Only a few short facts |
| Next.js replacing the dashboard | ❌ no | The current dashboard works without a build step |
| Reorganize everything into `apps/`, `core/`, `modules/` | ❌ not now | Breaks Docker, scripts, and tests without benefit to users |
| 15 audit documents | ❌ no | This page is enough |
