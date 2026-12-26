"""PostgreSQL com pgvector: onde a memória mora. O texto entra já cifrado; datas e vetores ficam legíveis para o banco buscar.

Uma tabela só. Toda chamada é curta e feita no laço principal; com o banco fora do ar, falha na hora e tenta de novo depois.
"""

import logging
import os
import threading
import time
from urllib.parse import quote

from faces import Problem
from meaning import SIZE

RETRY = 10  # segundos sem insistir depois de uma falha de conexão
TABLE = f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS memories (
  id text PRIMARY KEY, kind text NOT NULL, at double precision NOT NULL, session text NOT NULL DEFAULT '',
  owner text NOT NULL DEFAULT '', terms text[] NOT NULL DEFAULT '{{}}', body bytea NOT NULL, meaning vector({SIZE}));
CREATE INDEX IF NOT EXISTS memories_when ON memories (kind, at);
CREATE INDEX IF NOT EXISTS memories_terms ON memories USING gin (terms);
"""


def address():
    if url := os.getenv("DB_URL", ""):
        return url
    password = os.getenv("DB_PASSWORD", "")
    return f"postgresql://domus:{quote(password)}@{os.getenv('DB_HOST', 'db')}:{os.getenv('DB_PORT', '5432')}/domus" if password else ""


def pack(vector):
    return None if vector is None else "[" + ",".join(f"{x:.6f}" for x in vector) + "]"


def unpack(text):
    import numpy as np

    return None if text is None else np.array(text[1:-1].split(","), np.float32)


class Bank:
    def __init__(self, url):
        self.url, self.link, self.wait, self.lock = url, None, 0.0, threading.RLock()

    def connect(self):
        import psycopg

        self.link = psycopg.connect(self.url, autocommit=True, connect_timeout=2, tcp_user_timeout=3000, options="-c statement_timeout=4000", application_name="domusmind")
        self.link.execute(TABLE)

    def run(self, work):
        """Executa work(cursor) em uma transação: ou grava tudo ou nada."""
        import psycopg

        with self.lock:
            if not self.url or time.monotonic() < self.wait:
                raise down()
            for again in (True, False):
                try:
                    if not self.link or self.link.closed:
                        self.link = None
                        self.connect()
                    with self.link.transaction(), self.link.cursor() as c:
                        return work(c)
                except psycopg.Error as exc:
                    lost = not self.link or self.link.closed or isinstance(exc, psycopg.OperationalError)
                    fresh = self.link is None
                    if lost and self.link:
                        self.link.close()
                        self.link = None
                    if again and lost and not fresh:
                        continue  # o banco reiniciou: uma conexão nova resolve
                    if lost:
                        self.wait = time.monotonic() + RETRY
                    logging.getLogger("domus").warning("Banco da memória: %s", type(exc).__name__)  # sem a mensagem, que pode citar dados
                    raise down() from None

    # ── O que recall.Book usa ──
    def load(self, kinds):
        rows = self.run(lambda c: c.execute("SELECT id, kind, body, meaning::text FROM memories WHERE kind = ANY(%s) ORDER BY at, id", (list(kinds),)).fetchall())
        return [(i, k, bytes(b), unpack(m)) for i, k, b, m in rows]

    def write(self, rows=(), gone=()):
        """rows: (id, kind, at, session, owner, terms, body, vetor)."""
        def work(c):
            if gone:
                c.execute("DELETE FROM memories WHERE id = ANY(%s)", (list(gone),))
            if rows:
                c.executemany(
                    "INSERT INTO memories (id, kind, at, session, owner, terms, body, meaning) VALUES (%s,%s,%s,%s,%s,%s,%s,%s::vector) ON CONFLICT (id) DO UPDATE SET"
                    " kind=excluded.kind, at=excluded.at, session=excluded.session, owner=excluded.owner, terms=excluded.terms, body=excluded.body, meaning=excluded.meaning",
                    [(*r[:7], pack(r[7])) for r in rows])
        if rows or gone:
            self.run(work)

    def search(self, kind, owners, start, end, vector, terms, limit):
        """Candidatos por sentido, por palavra e os mais recentes: (body, semelhança)."""
        where, base = "kind=%s AND owner = ANY(%s) AND at BETWEEN %s AND %s", (kind, list(owners), start, end)
        near = pack(vector)

        def work(c):
            like, args = ("1 - (meaning <=> %s::vector)", (near,)) if near else ("NULL::float", ())
            found = {}
            if near:
                found.update({r[0]: r[1:] for r in c.execute(f"SELECT id, body, {like} FROM memories WHERE {where} AND meaning IS NOT NULL ORDER BY meaning <=> %s::vector LIMIT %s", (*args, *base, near, limit)).fetchall()})
            if terms:
                found.update({r[0]: r[1:] for r in c.execute(
                    f"SELECT id, body, {like} FROM memories WHERE {where} AND terms && %s ORDER BY cardinality(ARRAY(SELECT unnest(terms) INTERSECT SELECT unnest(%s::text[]))) DESC, at DESC LIMIT %s",
                    (*args, *base, terms, terms, limit)).fetchall()})
            found.update({r[0]: r[1:] for r in c.execute(f"SELECT id, body, {like} FROM memories WHERE {where} ORDER BY at DESC LIMIT %s", (*args, *base, limit)).fetchall()})
            return [(bytes(b), float(s or 0)) for b, s in found.values()]
        return self.run(work)

    def remove(self, kind, session=None, before=None):
        rule, args = "kind=%s", [kind]
        if session is not None:
            rule, args = rule + " AND session=%s", [*args, session]
        if before is not None:
            rule, args = rule + " AND at < %s", [*args, before]
        self.run(lambda c: c.execute("DELETE FROM memories WHERE " + rule, args))

    def page(self, kind, start, end, limit):
        return [bytes(b) for b, in self.run(lambda c: c.execute("SELECT body FROM memories WHERE kind=%s AND at >= %s AND at < %s ORDER BY at DESC, id LIMIT %s", (kind, start, end, limit)).fetchall())]

    def blank(self):
        self.run(lambda c: c.execute("UPDATE memories SET meaning=NULL WHERE meaning IS NOT NULL"))

    def bare(self, kind, limit):
        return [bytes(b) for b, in self.run(lambda c: c.execute("SELECT body FROM memories WHERE kind=%s AND meaning IS NULL ORDER BY at DESC LIMIT %s", (kind, limit)).fetchall())]

    def meanings(self, pairs):
        if pairs:
            self.run(lambda c: c.executemany("UPDATE memories SET meaning=%s::vector WHERE id=%s", [(pack(v), i) for i, v in pairs]))

    def count(self, kind):
        return self.run(lambda c: c.execute("SELECT count(*) FROM memories WHERE kind=%s", (kind,)).fetchone()[0])


def down():
    return Problem("bank_down", "O banco da memória está fora do ar. Ele volta sozinho quando o Docker estiver ligado.", 503)
