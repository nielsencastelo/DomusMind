"""Leitura periódica da fonte e retenção. À mão, uma vez: python -m app.workers.history_worker"""

import asyncio

from app.celery import celery_app
from app.core.database import WorkerSessionLocal
from app.services import history


async def _sync() -> str:
    return await history.sync(WorkerSessionLocal)


async def _purge() -> None:
    async with WorkerSessionLocal() as db:
        await history.purge(db)


@celery_app.task(name="app.workers.history_worker.sync_events")
def sync_events() -> str:
    return asyncio.run(_sync())


@celery_app.task(name="app.workers.history_worker.purge_events")
def purge_events() -> None:
    asyncio.run(_purge())


if __name__ == "__main__":
    print(sync_events())
