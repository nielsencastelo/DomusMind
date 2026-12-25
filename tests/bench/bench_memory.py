"""Memória do DomusMind comparada a um grafo temporal (Graphiti + Kuzu), com os mesmos fatos corrigidos. Tudo local.

Uso: python tests/bench/bench_memory.py nossa
     python tests/bench/bench_memory.py grafo [modelo do Ollama]   (ambiente com graphiti-core[kuzu]==0.29.3)
"""

import asyncio
import os
import re
import statistics
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ["GRAPHITI_TELEMETRY_ENABLED"] = "false"
START = datetime(2026, 12, 1, tzinfo=timezone.utc)
# fato, correção, pergunta, valor antigo, valor novo
CASES = [
    ("A reunião da escola é às 9 horas", "A reunião da escola é às 10 horas", "reunião da escola", "9", "10"),
    ("O portão fecha às 22 horas", "O portão fecha às 23 horas", "portão", "22", "23"),
    ("O encanador se chama Rui", "O encanador se chama Davi", "encanador", "rui", "davi"),
    ("A ração do cachorro é da marca Alfa", "A ração do cachorro é da marca Beta", "ração do cachorro", "alfa", "beta"),
    ("A Nina gosta de suco de uva", None, "Nina gosta", None, "uva"),
    ("O lixo sai na terça", "O lixo sai na quinta", "lixo", "terca", "quinta"),
]


def norm(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return set(re.findall(r"[a-z0-9]+", "".join(c for c in text if not unicodedata.combining(c))))


def verdict(texts, old, new):
    found = set().union(*(norm(t) for t in texts)) if texts else set()
    return new in found, bool(old and old in found)


def report(name, results, write, read):
    print(f"{name}: valor novo em {sum(a for a, _ in results)}/{len(results)}, valor antigo ainda presente em {sum(b for _, b in results)}/"
          f"{len(results)}, gravar mediana {statistics.median(write):.1f} ms, consultar mediana {statistics.median(read):.1f} ms")


def ours():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
    from app.services.facts import SURE, score

    kept, write, read, results = [], [], [], []
    for fact, fix, *_ in CASES:
        kept.append(fact)
    for _, fix, *_ in CASES:
        if not fix:
            continue
        t = time.perf_counter()
        asked = re.sub(r"\S*\d\S*", " ", fix)
        ranked = sorted(((score(asked, f), i) for i, f in enumerate(kept)), reverse=True)
        if ranked[0][0] >= SURE and ranked[0][0] > ranked[1][0]:
            kept[ranked[0][1]] = fix
        write.append((time.perf_counter() - t) * 1000)
    for *_, question, old, new in CASES:
        t = time.perf_counter()
        hits = [f for f in kept if score(question, f) >= .5]
        read.append((time.perf_counter() - t) * 1000)
        results.append(verdict(hits, old, new))
    report("regras (sem o banco)", results, write, read)


async def graph(model):
    from graphiti_core import Graphiti
    from graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
    from graphiti_core.driver.kuzu_driver import KuzuDriver
    from graphiti_core.embedder.openai import OpenAIEmbedder, OpenAIEmbedderConfig
    from graphiti_core.llm_client.config import LLMConfig
    from graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient
    from graphiti_core.nodes import EpisodeType

    url = "http://localhost:11434/v1"
    config = LLMConfig(api_key="local", model=model, small_model=model, base_url=url, temperature=0)
    driver = KuzuDriver(db=":memory:")
    driver._database = "casa"  # a 0.29.3 lê este campo, mas o driver do Kuzu não o cria
    g = Graphiti(
        graph_driver=driver, llm_client=OpenAIGenericClient(config=config),
        embedder=OpenAIEmbedder(OpenAIEmbedderConfig(api_key="local", embedding_model="bge-m3", embedding_dim=1024, base_url=url)),
        cross_encoder=OpenAIRerankerClient(config=config),
    )
    try:
        from graphiti_core.graph_queries import get_fulltext_indices
        from graphiti_core.driver.driver import GraphProvider
        for q in get_fulltext_indices(GraphProvider.KUZU):
            await g.driver.execute_query(q)
    except Exception as exc:
        print("índices:", type(exc).__name__, str(exc)[:150])
    write, read, results, failed = [], [], [], 0
    texts = [c[0] for c in CASES] + [c[1] for c in CASES if c[1]]
    for i, text in enumerate(texts):
        t = time.perf_counter()
        try:
            await asyncio.wait_for(g.add_episode(
                name=f"f{i}", episode_body=text, source=EpisodeType.text, source_description="pessoa",
                reference_time=START + timedelta(days=i), group_id="casa"), 60)
        except Exception as exc:
            failed += 1
            print("falhou:", text, type(exc).__name__, str(exc)[:120])
        write.append((time.perf_counter() - t) * 1000)
    for *_, question, old, new in CASES:
        t = time.perf_counter()
        edges = await g.search(question, group_ids=["casa"], num_results=3)
        read.append((time.perf_counter() - t) * 1000)
        valid = [e.fact for e in edges if not e.invalid_at and not e.expired_at]
        print("  ", question, "→", valid)
        results.append(verdict(valid, old, new))
    report(f"grafo com {model}, {failed} gravações falharam", results, write, read)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    ours() if sys.argv[1] == "nossa" else asyncio.run(graph(sys.argv[2] if len(sys.argv) > 2 else "qwen3:4b-instruct"))
