# Lembrar: memória e histórico no Studio

O que as pessoas contaram, quem elas apresentaram, o que aconteceu na casa e todas as conversas. Fica no PostgreSQL deste computador.

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Por que é assim, medições e limites |

| Código | Papel |
|---|---|
| `studio/recall.py` | Regras, leitura da fala, períodos e textos que vão ao modelo |
| `studio/bank.py` | PostgreSQL com pgvector: uma tabela, `memories` |
| `studio/meaning.py` | Sentido da frase em 384 números (embedding), no processador |
| `studio/server.py` | `memory_request`, `introduce`, `learn`, `past_note`, `audit`, `settle`, rotas `/memory` |
| `studio/web/memory.js` | Tela **Memória** |
| `studio/test_recall.py`, `test_bank.py` | Regras com banco simulado; PostgreSQL verdadeiro e descartável |
| `tests/bench/recall_real.py`, `bench_meaning.py` | Conversas com o Gemini real; qualidade da busca |

## Falar

| Diga | Resultado |
|---|---|
| "Minha irmã Júlia mora em Natal" | aprende sozinho, sem avisar |
| "Lembra que eu gosto da luz bem fraca à noite" | guarda e confirma |
| "Essa é a Lara, minha filha", com ela na câmera | guarda quem é e pede autorização para guardar o rosto |
| "Quem é essa?", em outra conversa | "Parece ser Lara. Lara é filha do usuário." |
| "Não gosto mais de café com açúcar" | corrige a memória antiga |
| "Esquece aquela informação da chave" | apaga da memória |
| "Não guarde esta conversa" | apaga e para de guardar esta conversa, também no histórico |
| "E aquele problema do automóvel?" | acha a conversa antiga pelo sentido, mesmo com outras palavras |
| "O que aconteceu na semana passada?", "há três dias", "em março" | responde pelo registro e diz quando a câmera não vigiava |

## O que fica guardado

| Dado | `kind` | O modelo lê? | Padrão |
|---|---|---|---|
| Memórias | `fact` | as que ajudam na pergunta | sim |
| Conversas, para lembrar | `talk` | até 5 parecidas; 12 se perguntarem delas | sim |
| **Histórico completo, para auditoria** | `log` | **nunca** | sim |
| Visitas nas câmeras, avisos e aparelhos | `event`, `span` | se perguntarem do passado | sim |

- Prazo: para sempre. Pode ser 1 ano, 90 ou 30 dias. Cada item desliga em separado na tela **Memória**; desligar apaga.
- Nunca há imagem nem áudio.
- Com o Gemini, as memórias e os trechos que ajudam vão ao Google junto com a pergunta; a fala que parece contar algo vai ao leitor que aprende. No modo local, nada sai.

## Histórico para auditoria

- Registra toda fala e resposta do painel, da Alexa e dos satélites, os erros e o que as rotinas disseram, com data, canal, pessoa reconhecida, modelo e tempo.
- Em **Memória → Histórico das conversas**: procurar por palavra ou dia, baixar em planilha (`/memory/log.csv`) ou apagar.
- **Esquecer uma memória não apaga o histórico.** Para isso, use **Apagar histórico**.
- Fala com senha ou código vira "[fala com senha ou código: não guardada]". Conversa recusada deixa só a marca de que existiu.
- A planilha baixada não é cifrada.

## De quem é cada memória

- Quem é reconhecido por rosto ou voz tem as suas, que só entram na conversa com ele. Sem reconhecer, a memória vale para a casa.
- **Quem abre o painel vê tudo.** É uma separação de conversa, não um cofre entre moradores.

## Banco

- Contêiner `db` de `studio/compose.yaml`, volume `memory_data`, porta 5433 só neste computador. A senha é `DB_PASSWORD`, criada por `setup_studio.py`.
- O texto entra cifrado com a `STORAGE_KEY`. **Ficam legíveis no banco:** datas, tipo, código da conversa e os vetores, dos quais dá para deduzir o assunto.
- Sem o banco, o Domus conversa e controla a casa, mas não lembra. As conversas esperam na memória do processo e entram quando ele volta.
- **Cópia de segurança:** `docker compose -f studio/compose.yaml exec db pg_dump -U domus domus > memoria.sql`, junto com o `studio/.env`. Sem a `STORAGE_KEY`, a cópia não abre.

**Situação (26/12/2026):** 🟢 testes simulados, PostgreSQL real, tela no Chrome e 20 de 20 conversas com o Gemini real. 🔴 Falta uso com moradores, rostos e câmeras reais.
