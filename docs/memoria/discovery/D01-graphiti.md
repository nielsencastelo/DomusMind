# D01 · Um banco de grafos melhora a memória? ❌ descartada

**Data:** 25/12/2026 · **Hipótese:** o [Graphiti](https://github.com/getzep/graphiti), que guarda fatos com validade no tempo, corrige memórias melhor que as nossas regras.

**Critério, definido antes:** adotar só com mais acertos após uma correção, sem exigir servidor novo e com gravação em poucos segundos.

**Teste:** `tests/bench/bench_memory.py`, em português, com 6 fatos corrigidos uma vez e consultados. Graphiti 0.29.3 com Kuzu embutido, Ollama local, RTX A2000 12 GB,
telemetria desligada. Uma execução por modelo.

| Solução | Valor novo na resposta | Valor antigo ainda aparece | Gravar, mediana | Consultar, mediana | Falhas ao gravar |
|---|---|---|---|---|---|
| Regras do DomusMind, sem banco | 6 de 6 | 0 de 6 | ~0,1 ms | ~0,1 ms | 0 |
| Graphiti, `qwen3:4b-instruct` | 1 de 6 | — | 4,4 s | 45 ms | 1 |
| Graphiti, `qwen3:14b` | 1 de 6 | 0 de 6 | 54 s | 57 ms | 4 |

**Conclusão:** não adotar. Com modelos que cabem nesta placa, erra mais e ocupa a GPU a cada gravação. As versões novas não trazem mais o Kuzu, e os outros bancos exigem mais um servidor.

**Limites:** amostra pequena e parecida com as frases que as regras conhecem, o que favorece as regras. Não mede modelos maiores nem de nuvem.
O tempo das regras não inclui PostgreSQL nem embedding.
