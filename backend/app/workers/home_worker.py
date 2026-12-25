"""Avisos por minuto e limpeza por hora. À mão, uma vez: python -m app.workers.home_worker"""

import asyncio

from app.celery import celery_app
from app.core.database import WorkerSessionLocal
from app.services import alerts, facts


async def _check() -> str:
    return await alerts.check(WorkerSessionLocal)


async def _purge() -> None:
    async with WorkerSessionLocal() as db:
        await alerts.purge(db)
    from app.core.redis import close_redis

    try:
        async with WorkerSessionLocal() as db:
            await facts.purge(db)
    finally:
        await close_redis()  # cada tarefa tem o próprio laço


@celery_app.task(name="app.workers.home_worker.check_alerts")
def check_alerts() -> str:
    return asyncio.run(_check())


@celery_app.task(name="app.workers.home_worker.purge_personal")
def purge_personal() -> None:
    asyncio.run(_purge())


if __name__ == "__main__":
    print(check_alerts())
