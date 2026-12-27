# Studio and Platform: What Stays, What Comes, and What Remains

December 26, 2026. Evaluation of a broad audit proposal, comprising 15 documents and a potential new architecture, based on real-world usage: **only Studio**.

## Conclusion

The **Studio is the product**. On December 26, 2026, the owner approved removing the Platform (`backend/`, `frontend/`, `docker-compose.yml`, `nginx.conf`) and the `notebooks/` folders. The last version including them is tag `platform-2.0.5`: `git checkout platform-2.0.5 -- backend` retrieves the folder back.

The "DomusMind" modes have been removed from the screen. The routes `core` and `/ask` under the `/status/domus` path remain on the server, unused, because `test_studio.py` protects them.

## Item by item

| Proposal idea | Decision | Reason |
|---|---|---|
| A single Domus, no backend selection | ✅ already implemented in conversation | |
| Memory that lasts, learns, corrects, and forgets | ✅ **completed** | [remember/](lembrar/README.md) |
| "What happened yesterday?" with gaps in coverage | ✅ **completed** | Same as above |
| Memory separated by resident | ✅ **completed** in conversation | By face or voice; no permission required |
| Routines, multiple cameras, action approvals | ✅ already exists | [routines/](rotinas/README.md) |
| Suggest automations based on habits | 🕐 to be done later | Requires weeks of historical data, which is now being stored |
| Detect animals, deliveries, and vehicles | 🕐 to be done later | The current person detection model recognizes other classes; measurement is missing |
| Export data | ✅ historical data in spreadsheet; the rest via `pg_dump` | [remember/](lembrar/README.md) |
| Split `studio/server.py` (over 3,000 lines) | 🕐 next step in organization | Valid, but as a separate phase and without changing behavior |
| PostgreSQL with pgvector | ✅ **completed**, after request from owner | Long-term memory, semantic search, and audit history support |
| Redis, Celery, LangGraph | ❌ not needed | No current function requires them |
| RAG for everything | ❌ not needed | Only a few short facts |
| Next.js replacing the dashboard | ❌ not needed | The current dashboard works without requiring a build step |
| Reorganize everything into `apps/`, `core/`, `modules/` | ❌ not now | Breaks Docker, scripts, and tests without benefit to users |
| 15 audit documents | ❌ not needed | This page is sufficient |
