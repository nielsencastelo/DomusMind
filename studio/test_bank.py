"""O PostgreSQL com pgvector de verdade, em um banco descartável. DM_TEST_DB vem de tests/run_wsl.sh; sem ele, a suíte falha."""

import os
import time
import unittest

import numpy as np
from testkit import Shelf, home, s

import bank
import faces
import meaning
import recall

URL = os.environ["DM_TEST_DB"]
s.sense = meaning.Engine(faces.FOLDER)


def filled(shelf):
    """A mesma história em qualquer banco, com o modelo de sentido verdadeiro."""
    book = recall.Book(shelf, s.vault, b"teste")
    book.open()
    now = time.time()
    for i, (person, q, a) in enumerate([
        ("", "quero viajar para Natal em março", "Boa ideia."), ("", "o Thor comeu meu sapato", "Que cachorro levado!"), ("Ana", "marquei consulta no cardiologista", "Certo."),
        ("", "qual a capital da França?", "Paris."), ("", "a receita de lasanha da minha avó leva ricota", "Deve ficar ótima."),
    ]):
        book.tell("s", person, q, a, now - 86400 * (i + 1))
    book.put("Lara é filha do usuário")
    assert len(book.fresh) == 5  # guardar um fato não grava conversas sem vetor
    ids = book.pending()
    book.vectors.update({i: v for (i, _), v in zip(ids, s.sense.embed([t for _, t in ids]))})
    book.save()
    return book


class Database(unittest.TestCase):
    def setUp(self):
        self.shelf = bank.Bank(URL)
        self.shelf.run(lambda c: c.execute("DROP TABLE IF EXISTS memories"))
        self.shelf.link.close()
        self.addCleanup(lambda: self.shelf.link and self.shelf.link.close())

    def find(self, book, question, person="", limit=5):
        return [x.q for x, *_ in book.recall(question, s.sense.embed([question])[0], person, 0, time.time(), limit)]

    def test_same_answers_as_the_fake(self):
        real, fake = filled(self.shelf), filled(Shelf())
        for q in ("e aquele passeio nas férias?", "o que o cachorro fez com o meu tênis?", "como faço aquela massa?", "algo de coração?"):
            for person in ("", "Ana"):
                self.assertEqual(self.find(real, q, person), self.find(fake, q, person), q)
        self.assertEqual(self.find(real, "o que o cachorro fez com o meu tênis?")[0], "o Thor comeu meu sapato")
        self.assertEqual(self.find(real, "e aquele passeio nas férias?")[0], "quero viajar para Natal em março")
        self.assertEqual(self.find(real, "como faço aquela massa?")[0], "a receita de lasanha da minha avó leva ricota")
        self.assertNotIn("marquei consulta no cardiologista", self.find(real, "algo de coração?"))
        self.assertIn("marquei consulta no cardiologista", self.find(real, "algo de coração?", "Ana"))

    def test_text_is_encrypted_and_survives_reopening(self):
        filled(self.shelf)
        raw = repr(self.shelf.run(lambda c: c.execute("SELECT id, kind, session, owner, terms, body FROM memories").fetchall()))
        for word in ("Lara", "Natal", "Ana", "lasanha"):
            self.assertNotIn(word, raw)
        again = recall.Book(bank.Bank(URL), s.vault, b"teste")
        again.open()
        self.addCleanup(again.shelf.link.close)
        self.assertEqual([f.text for f in again.data.facts], ["Lara é filha do usuário"])
        self.assertAlmostEqual(float(np.linalg.norm(next(iter(again.vectors.values())))), 1, 3)
        self.assertEqual(again.shelf.count("talk"), 5)

    def test_missing_meanings_are_filled_later(self):
        book = filled(self.shelf)
        self.shelf.run(lambda c: c.execute("UPDATE memories SET meaning=NULL"))
        old = book.bare()
        self.assertEqual(len(old), 5)
        book.vectors.update({x.id: v for x, v in zip(old, s.sense.embed([x.q for x in old]))})
        book.dress(old)
        self.assertEqual(book.bare(), [])
        self.assertEqual(self.find(book, "como faço aquela massa?")[0], "a receita de lasanha da minha avó leva ricota")

    def test_forget_wipe_and_retention(self):
        book = filled(self.shelf)
        book.tell("s", "", "essa é a Lara, minha filha", "Lara é sua filha, que bom!")
        book.save()
        book.drop(book.data.facts[0].id)
        self.assertEqual(self.shelf.count("fact"), 0)
        self.assertFalse([x for x in book.talks() if "Lara" in x.q])
        book.log("s", "liga a luz", "Pronto, liguei a luz.")
        book.save()
        self.assertEqual([x.q for x in book.history(0, time.time() + 1, "liguei")], ["liga a luz"])
        self.assertEqual(book.history(0, time.time() - 60), [])
        book.settings(days=365)
        book.expire_talks(time.time() + 363 * 86400)
        self.assertEqual(self.shelf.count("talk"), 1)
        book.wipe("talks")
        self.assertEqual(self.shelf.count("talk"), 0)

    def test_reconnects_and_reports_offline(self):
        book = filled(self.shelf)
        other = bank.Bank(URL)
        other.run(lambda c: c.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE pid <> pg_backend_pid() AND application_name='domusmind'"))
        other.link.close()
        self.assertEqual(self.shelf.count("fact"), 1)  # conexão nova, sem erro
        gone = bank.Bank("postgresql://x:x@127.0.0.1:1/x")
        for _ in range(2):
            start = time.monotonic()
            with self.assertRaises(faces.Problem):
                gone.count("fact")
        self.assertLess(time.monotonic() - start, .05)  # não insiste a cada pergunta
        self.assertTrue(book.ready)

    def test_thousands_of_conversations_stay_fast(self):
        book, rng, now = filled(self.shelf), np.random.default_rng(1), time.time()
        noise = rng.normal(size=(20000, meaning.SIZE)).astype(np.float32)
        body = s.vault.encrypt(recall.Talk(at=now, session="z", q="conversa qualquer", a="certo").model_dump_json().encode())

        def fill(c):
            with c.copy("COPY memories (id, kind, at, session, owner, terms, body, meaning) FROM STDIN") as copy:
                for i, v in enumerate(noise):
                    copy.write_row((f"n{i}", "talk", now - i, "z", "", [], body, bank.pack(v / np.linalg.norm(v))))
        self.shelf.run(fill)
        vector = s.sense.embed(["o que o cachorro fez com o meu tênis?"])[0]
        start = time.monotonic()
        found = book.recall("o que o cachorro fez com o meu tênis?", vector, "", 0, now)
        spent = time.monotonic() - start
        print(f"20 mil conversas: {spent * 1000:.0f} ms")
        self.assertEqual(found[0][0].q, "o Thor comeu meu sapato")
        self.assertLess(spent, 1)


if __name__ == "__main__":
    unittest.main()
