"""Tarefas da ponte v2 em RAM: deduplicação, limites, expiração e cancelamento."""

import asyncio
import time
from collections import OrderedDict

RUN_LIMIT = 35
KEEP = 50  # segundos em que a resposta pode ser recuperada
TOMBSTONE = 300  # segundos em que um request_id repetido não abre nova captura
MAX_JOBS = 128
MAX_RUNNING = 12


class Conflict(Exception):
    """request_id repetido com conteúdo diferente."""


class Busy(Exception):
    """Limite global ou terminal já ocupado."""


class Job:
    def __init__(self, owner, request_id, conversation, digest, trace):
        self.owner, self.request_id = owner, request_id
        self.conversation, self.digest, self.trace = conversation, digest, trace
        self.created = time.monotonic()
        self.task = None
        self.result = None
        self.cancelled = False

    @property
    def age(self):
        return time.monotonic() - self.created

    @property
    def state(self):
        if self.cancelled:
            return "cancelled"
        if self.age >= KEEP:
            return "expired"
        if self.result is None:
            return "pending"
        return "completed" if self.result["ok"] else "failed"

    def cancel(self):
        if self.result is None and self.state == "pending":
            self.cancelled = True
        if self.task and not self.task.done():
            self.task.cancel()

    def forget(self):
        if self.task and not self.task.done():
            self.task.cancel()
        self.result = None


class Jobs:
    def __init__(self):
        self.items: OrderedDict = OrderedDict()

    def sweep(self):
        for key, job in list(self.items.items()):
            if job.age >= KEEP:
                job.forget()
            if job.age >= TOMBSTONE:
                del self.items[key]

    def find(self, owner, request_id, digest):
        job = self.items.get((owner, request_id))
        if job and job.digest != digest:
            raise Conflict
        return job

    def start(self, owner, request_id, conversation, digest, trace, work):
        self.sweep()
        running = [j for j in self.items.values() if j.state == "pending"]
        if len(running) >= MAX_RUNNING or any(j.owner == owner for j in running):
            raise Busy
        while len(self.items) >= MAX_JOBS:
            # Só chega aqui com itens já encerrados: há no máximo MAX_RUNNING pendentes.
            oldest = next(k for k, j in self.items.items() if j.state != "pending")
            del self.items[oldest]
        job = Job(owner, request_id, conversation, digest, trace)
        self.items[(owner, request_id)] = job

        async def runner():
            job.result = await work()

        job.task = asyncio.create_task(runner())
        asyncio.get_running_loop().call_later(KEEP, job.forget)
        return job

    def latest(self, owner, conversation):
        for job in reversed(self.items.values()):
            if job.owner == owner and job.conversation == conversation:
                return job
        return None

    def cancel_owner(self, owner=None):
        for key, job in list(self.items.items()):
            if owner is None or job.owner == owner:
                job.cancel()
                job.cancelled, job.result = True, None
                if owner is None:
                    del self.items[key]
